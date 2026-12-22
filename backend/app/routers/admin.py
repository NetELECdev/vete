from datetime import datetime, time, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from deps import solo_admin
from supabase_cliente import sb_servicio

router = APIRouter(prefix="/admin", tags=["admin"])

ZONA = ZoneInfo("America/Argentina/Buenos_Aires")
DIAS_MODERACION = 30


def _contar(consulta) -> int:
    res = consulta.limit(1).execute()
    return res.count or 0


@router.get("/resumen")
def resumen(_: dict = Depends(solo_admin)):
    sb = sb_servicio()
    ahora = datetime.now(ZONA)
    inicio_mes = datetime.combine(ahora.date().replace(day=1), time.min, ZONA)
    hace_30 = (ahora - timedelta(days=30)).isoformat()
    c = lambda t: sb.table(t).select("id", count="exact")  # noqa: E731

    negocios = {
        e: _contar(c("prestadores").eq("estado", e))
        for e in ("pendiente", "aprobado", "rechazado", "suspendido")
    }
    return {
        "usuarios": _contar(c("usuarios")),
        "usuarios_nuevos_30d": _contar(c("usuarios").gte("creado_en", hace_30)),
        "mascotas": _contar(c("mascotas").is_("fallecida_en", "null")),
        "negocios": negocios,
        "negocios_prueba": _contar(c("prestadores").eq("es_prueba", True)),
        "turnos_mes": _contar(c("turnos").gte("inicio", inicio_mes.isoformat()).neq("estado", "cancelado")),
        "pendientes": {
            "negocios": negocios["pendiente"],
            "resenas": _contar(c("resenas").eq("reportada", True)),
            "perdidas": _contar(c("perdidas").gt("reportes", 0).eq("estado", "activa")),
            "lugares": _contar(c("lugares").eq("estado", "pendiente")),
        },
    }


@router.get("/moderacion")
def moderacion(_: dict = Depends(solo_admin)):
    sb = sb_servicio()
    desde = (datetime.now(ZONA) - timedelta(days=DIAS_MODERACION)).isoformat()
    perdidas = (
        sb.table("perdidas").select("id, tipo, nombre, especie, descripcion, zona, reportes, creado_en")
        .gt("reportes", 0).eq("estado", "activa").order("reportes", desc=True).limit(100).execute().data
    )
    memoriales = (
        sb.table("memoriales").select("mascota_id, mensaje, velas, creado_en, mascota:mascotas(nombre, especie)")
        .eq("publico", True).gte("actualizado_en", desde).order("actualizado_en", desc=True).limit(100).execute().data
    )
    opiniones = (
        sb.table("lugar_opiniones").select("id, sigue, comentario, creado_en, lugar:lugares(id, nombre)")
        .not_.is_("comentario", "null").gte("actualizado_en", desde).order("actualizado_en", desc=True).limit(100).execute().data
    )
    return {"dias": DIAS_MODERACION, "perdidas": perdidas, "memoriales": memoriales, "opiniones": opiniones}


@router.post("/memoriales/{mascota_id}/ocultar")
def ocultar_memorial(mascota_id: UUID, _: dict = Depends(solo_admin)):
    res = sb_servicio().table("memoriales").update({"publico": False}).eq("mascota_id", str(mascota_id)).execute().data
    if not res:
        raise HTTPException(404, "No existe ese memorial")
    return {"ok": True}


@router.post("/opiniones/{opinion_id}/quitar-comentario")
def quitar_comentario(opinion_id: UUID, _: dict = Depends(solo_admin)):
    res = sb_servicio().table("lugar_opiniones").update({"comentario": None}).eq("id", str(opinion_id)).execute().data
    if not res:
        raise HTTPException(404, "No existe esa opinión")
    return {"ok": True}


class MarcaPrueba(BaseModel):
    es_prueba: bool


@router.post("/prestadores/{prestador_id}/prueba")
def marcar_prueba(prestador_id: UUID, datos: MarcaPrueba, _: dict = Depends(solo_admin)):
    res = sb_servicio().table("prestadores").update({"es_prueba": datos.es_prueba}).eq("id", str(prestador_id)).execute().data
    if not res:
        raise HTTPException(404, "No existe ese negocio")
    return {"ok": True, "es_prueba": datos.es_prueba}


DATOS_PRUEBA: list[tuple[str, str, str, str]] = [
    ("prestadores", "nombre", "Negocios de prueba (con sus servicios, productos, pedidos, adopciones y campañas)", "20b_borrar_comercios_de_prueba.sql"),
    ("contenidos", "titulo", "Consejos, noticias y programas de prueba", "30c_borrar_contenidos_de_prueba.sql"),
    ("perdidas", "nombre", "Avisos de perdidas y encontradas de prueba", "33c_borrar_perdidas_de_prueba.sql"),
    ("lugares", "nombre", "Lugares pet friendly de prueba", "35c_borrar_lugares_de_prueba.sql"),
]


@router.get("/datos-prueba")
def datos_prueba(_: dict = Depends(solo_admin)):
    sb = sb_servicio()
    grupos = []
    for tabla, campo, titulo, sql in DATOS_PRUEBA:
        filas = sb.table(tabla).select(f"id, {campo}").eq("es_prueba", True).limit(50).execute().data
        grupos.append({
            "tabla": tabla,
            "titulo": titulo,
            "sql": f"backend/sql/{sql}",
            "items": [f.get(campo) or "(sin nombre)" for f in filas],
        })
    return grupos
