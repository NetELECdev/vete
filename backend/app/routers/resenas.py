from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field

from deps import Limitador, exigir_rol, limitar_publico, solo_admin, usuario_actual
from supabase_cliente import sb_servicio

router = APIRouter(tags=["reseñas"])

limitar_resenas = Limitador(20, 3600, "Demasiadas reseñas seguidas. Probá más tarde")
DIAS_PARA_RESENAR = 60
DIAS_PARA_EDITAR = 30


class NuevaResena(BaseModel):
    puntaje: int = Field(ge=1, le=5)
    comentario: str | None = Field(default=None, max_length=1000)


class Respuesta(BaseModel):
    respuesta: str | None = Field(default=None, max_length=1000)


class Reporte(BaseModel):
    motivo: str = Field(min_length=3, max_length=300)


class Moderacion(BaseModel):
    oculta: bool


def _nombre_corto(nombre: str | None) -> str:
    partes = (nombre or "").split()
    if not partes:
        return "Tutor de Vete"
    return partes[0] + (f" {partes[-1][0]}." if len(partes) > 1 else "")


def _limpio(t: str | None) -> str | None:
    return (t or "").strip() or None


def promedios(ids: list[str]) -> dict[str, dict]:
    if not ids:
        return {}
    filas = (
        sb_servicio().table("resenas").select("prestador_id, puntaje")
        .in_("prestador_id", ids).eq("oculta", False).limit(10000).execute().data
    )
    acc: dict[str, list[int]] = {}
    for f in filas:
        acc.setdefault(f["prestador_id"], []).append(f["puntaje"])
    return {k: {"promedio": round(sum(v) / len(v), 1), "cantidad": len(v)} for k, v in acc.items()}


def _turno_propio(turno_id: str, usuario_id: str) -> dict:
    sb = sb_servicio()
    res = sb.table("turnos").select("id, prestador_id, mascota_id, estado, inicio").eq("id", turno_id).limit(1).execute().data
    if not res:
        raise HTTPException(404, "No existe ese turno")
    t = res[0]
    if not sb.table("mascota_tutores").select("id").eq("mascota_id", t["mascota_id"]).eq("usuario_id", usuario_id).eq("estado", "activo").limit(1).execute().data:
        raise HTTPException(404, "No existe ese turno")
    return t


@router.get("/publico/prestadores/{prestador_id}/resenas", dependencies=[Depends(limitar_publico)])
def publicas(prestador_id: UUID, response: Response, pagina: int = Query(default=1, ge=1, le=50)):
    pid = str(prestador_id)
    por_pagina = 10
    filas = (
        sb_servicio().table("resenas")
        .select("id, puntaje, comentario, respuesta, respondida_en, creado_en, usuario:usuarios(nombre)")
        .eq("prestador_id", pid).eq("oculta", False).order("creado_en", desc=True)
        .range((pagina - 1) * por_pagina, pagina * por_pagina).execute().data
    )
    for f in filas:
        f["autor"] = _nombre_corto((f.pop("usuario", None) or {}).get("nombre"))
    response.headers["Cache-Control"] = "public, max-age=120"
    return {**promedios([pid]).get(pid, {"promedio": None, "cantidad": 0}), "items": filas[:por_pagina], "hay_mas": len(filas) > por_pagina}


@router.post("/mis-turnos/{turno_id}/resena", status_code=201, dependencies=[Depends(limitar_resenas)])
def resenar(turno_id: UUID, datos: NuevaResena, usuario: dict = Depends(usuario_actual)):
    t = _turno_propio(str(turno_id), usuario["id"])
    if t["estado"] != "atendido":
        raise HTTPException(400, "Solo podés opinar sobre turnos atendidos")
    if datetime.fromisoformat(t["inicio"]) < datetime.now(timezone.utc) - timedelta(days=DIAS_PARA_RESENAR):
        raise HTTPException(400, f"Pasaron más de {DIAS_PARA_RESENAR} días desde el turno")
    sb = sb_servicio()
    if sb.table("prestador_miembros").select("id").eq("prestador_id", t["prestador_id"]).eq("usuario_id", usuario["id"]).eq("activo", True).limit(1).execute().data:
        raise HTTPException(403, "No podés opinar sobre tu propio negocio")
    ya = sb.table("resenas").select("id, usuario_id, creado_en").eq("turno_id", t["id"]).limit(1).execute().data
    fila = {"puntaje": datos.puntaje, "comentario": _limpio(datos.comentario)}
    if ya:
        if ya[0]["usuario_id"] != usuario["id"]:
            raise HTTPException(409, "Otra persona ya opinó sobre este turno")
        if datetime.fromisoformat(ya[0]["creado_en"]) < datetime.now(timezone.utc) - timedelta(days=DIAS_PARA_EDITAR):
            raise HTTPException(400, "Ya no se puede cambiar esta reseña")
        return sb.table("resenas").update({**fila, "reportada": False}).eq("id", ya[0]["id"]).execute().data[0]
    return sb.table("resenas").insert({**fila, "prestador_id": t["prestador_id"], "turno_id": t["id"], "usuario_id": usuario["id"]}).execute().data[0]


@router.get("/mis-resenas")
def mis_resenas(usuario: dict = Depends(usuario_actual)):
    return sb_servicio().table("resenas").select("id, turno_id, puntaje, comentario, respuesta").eq("usuario_id", usuario["id"]).limit(500).execute().data


@router.get("/prestadores/{prestador_id}/resenas")
def del_negocio(prestador_id: UUID, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, {"titular", "profesional", "recepcion"})
    filas = (
        sb_servicio().table("resenas")
        .select("id, puntaje, comentario, respuesta, respondida_en, reportada, oculta, creado_en, usuario:usuarios(nombre), turno:turnos(inicio, mascota:mascotas(nombre))")
        .eq("prestador_id", pid).order("creado_en", desc=True).limit(300).execute().data
    )
    for f in filas:
        f["autor"] = _nombre_corto((f.pop("usuario", None) or {}).get("nombre"))
    return {**promedios([pid]).get(pid, {"promedio": None, "cantidad": 0}), "items": filas}


@router.put("/prestadores/{prestador_id}/resenas/{resena_id}/respuesta")
def responder(prestador_id: UUID, resena_id: UUID, datos: Respuesta, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, {"titular"})
    texto = _limpio(datos.respuesta)
    res = (
        sb_servicio().table("resenas")
        .update({"respuesta": texto, "respondida_en": datetime.now(timezone.utc).isoformat() if texto else None})
        .eq("id", str(resena_id)).eq("prestador_id", pid).execute().data
    )
    if not res:
        raise HTTPException(404, "No existe esa reseña")
    return {"ok": True}


@router.post("/prestadores/{prestador_id}/resenas/{resena_id}/reportar")
def reportar(prestador_id: UUID, resena_id: UUID, datos: Reporte, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, {"titular"})
    res = (
        sb_servicio().table("resenas").update({"reportada": True, "reporte_motivo": datos.motivo.strip()})
        .eq("id", str(resena_id)).eq("prestador_id", pid).execute().data
    )
    if not res:
        raise HTTPException(404, "No existe esa reseña")
    return {"ok": True}


@router.get("/admin/resenas")
def reportadas(_: dict = Depends(solo_admin)):
    return (
        sb_servicio().table("resenas")
        .select("id, puntaje, comentario, respuesta, reporte_motivo, oculta, creado_en, negocio:prestadores(id, nombre), usuario:usuarios(nombre, email)")
        .eq("reportada", True).order("actualizado_en", desc=True).limit(200).execute().data
    )


@router.post("/admin/resenas/{resena_id}")
def moderar(resena_id: UUID, datos: Moderacion, _: dict = Depends(solo_admin)):
    res = sb_servicio().table("resenas").update({"oculta": datos.oculta, "reportada": False}).eq("id", str(resena_id)).execute().data
    if not res:
        raise HTTPException(404, "No existe esa reseña")
    return {"ok": True}
