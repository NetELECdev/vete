from datetime import date, datetime, time, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException

import modulos as mod
from deps import TODOS_LOS_ROLES, exigir_rol, usuario_actual
from routers.calificaciones import pendientes as calificaciones_pendientes
from supabase_cliente import sb_servicio

router = APIRouter(tags=["hoy"])

ZONA = ZoneInfo("America/Argentina/Buenos_Aires")
TOPE = 500


def _ids(consulta) -> int:
    return len(consulta.limit(TOPE).execute().data)


@router.get("/prestadores/{prestador_id}/hoy")
def resumen_hoy(prestador_id: UUID, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, TODOS_LOS_ROLES)
    sb = sb_servicio()
    filas = sb.table("prestadores").select("tipo").eq("id", pid).limit(1).execute().data
    if not filas:
        raise HTTPException(404, "No encontramos ese negocio")
    try:
        extra = sb.table("prestadores").select("modulos").eq("id", pid).limit(1).execute().data
        elegidos = (extra[0].get("modulos") if extra else None) or []
    except Exception:
        elegidos = []
    activos = set(mod.activos(filas[0]["tipo"], elegidos))

    hoy: date = datetime.now(ZONA).date()
    ini = datetime.combine(hoy, time.min, ZONA)
    fin = ini + timedelta(days=1)
    r: dict = {"fecha": hoy.isoformat(), "modulos": sorted(activos)}

    if "agenda" in activos:
        r["turnos"] = (
            sb.table("turnos")
            .select("id, inicio, fin, estado, mascota:mascotas(nombre, especie), servicio:servicios(nombre), profesional:usuarios!turnos_profesional_id_fkey(nombre)")
            .eq("prestador_id", pid).gte("inicio", ini.isoformat()).lt("inicio", fin.isoformat())
            .neq("estado", "cancelado").order("inicio").limit(100).execute().data
        )
        r["turnos_por_confirmar"] = _ids(
            sb.table("turnos").select("id").eq("prestador_id", pid).eq("estado", "pedido").gte("inicio", datetime.now(ZONA).isoformat())
        )

    if "estadias" in activos:
        h = hoy.isoformat()
        base = lambda: sb.table("estadias").select("id").eq("prestador_id", pid)  # noqa: E731
        r["estadias"] = {
            "pedidas": _ids(base().eq("estado", "pedida")),
            "entran": _ids(base().eq("estado", "confirmada").eq("desde", h)),
            "salen": _ids(base().eq("estado", "confirmada").eq("hasta", h)),
            "alojadas": _ids(base().eq("estado", "confirmada").lte("desde", h).gt("hasta", h)),
        }

    if "productos" in activos:
        r["pedidos"] = {
            "nuevos": _ids(sb.table("pedidos").select("id").eq("prestador_id", pid).eq("estado", "nuevo")),
            "en_curso": _ids(sb.table("pedidos").select("id").eq("prestador_id", pid).in_("estado", ["confirmado", "listo", "enviado"])),
        }

    if "recetas" in activos:
        r["reposiciones"] = _ids(sb.table("pedidos_receta").select("id").eq("prestador_id", pid).eq("estado", "pendiente"))

    if "adopciones" in activos:
        ids = [a["id"] for a in sb.table("adopciones").select("id").eq("prestador_id", pid).limit(TOPE).execute().data]
        r["solicitudes_adopcion"] = (
            _ids(sb.table("adopcion_solicitudes").select("id").in_("adopcion_id", ids).eq("estado", "enviada")) if ids else 0
        )

    if "campanas" in activos:
        ids = [c["id"] for c in sb.table("campanas").select("id").eq("prestador_id", pid).limit(TOPE).execute().data]
        r["aportes_por_confirmar"] = (
            _ids(sb.table("campana_aportes").select("id").in_("campana_id", ids).eq("estado", "avisado")) if ids else 0
        )

    if "resenas" in activos:
        desde = (datetime.now(ZONA) - timedelta(days=90)).isoformat()
        r["resenas_sin_responder"] = _ids(
            sb.table("resenas").select("id").eq("prestador_id", pid).eq("oculta", False).is_("respuesta", "null").gte("creado_en", desde)
        )

    if activos & {"agenda", "estadias"}:
        r["mensajes_sin_leer"] = _ids(
            sb.table("mensajes").select("id").eq("prestador_id", pid).eq("lado", "tutor").is_("leido_en", "null")
        )
        r["tutores_para_calificar"] = len(calificaciones_pendientes(prestador_id, usuario))

    return r
