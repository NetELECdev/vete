from datetime import datetime, timezone
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from avisos import avisar_miembros, avisar_usuario
from config import config
from deps import TODOS_LOS_ROLES, Limitador, exigir_rol, usuario_actual
from routers.mascotas import _mi_vinculo
from supabase_cliente import sb_servicio

router = APIRouter(tags=["visitas y recetas"])

limitar_pedidos = Limitador(20, 3600, "Hiciste muchos pedidos seguidos. Probá más tarde")
CLINICOS = {"titular", "profesional"}


class Nota(BaseModel):
    nota: str | None = Field(default=None, max_length=2000)


class PedidoReceta(BaseModel):
    mensaje: str | None = Field(default=None, max_length=500)


class RespuestaPedido(BaseModel):
    estado: Literal["aprobado", "rechazado"]
    respuesta: str | None = Field(default=None, max_length=500)


def _atencion_de(mid: str, aid: str) -> dict:
    res = sb_servicio().table("atenciones").select("id, prestador_id").eq("id", aid).eq("mascota_id", mid).limit(1).execute().data
    if not res:
        raise HTTPException(404, "No existe esa atención")
    return res[0]


@router.put("/mis-mascotas/{mascota_id}/atenciones/{atencion_id}/nota")
def guardar_nota(mascota_id: UUID, atencion_id: UUID, datos: Nota, usuario: dict = Depends(usuario_actual)):
    mid, aid = str(mascota_id), str(atencion_id)
    _mi_vinculo(usuario["id"], mid)
    _atencion_de(mid, aid)
    sb = sb_servicio()
    texto = (datos.nota or "").strip()
    if not texto:
        sb.table("atencion_notas").delete().eq("atencion_id", aid).execute()
        return {"nota": None}
    sb.table("atencion_notas").upsert(
        {"atencion_id": aid, "mascota_id": mid, "nota": texto, "editado_por": usuario["id"]}, on_conflict="atencion_id"
    ).execute()
    return {"nota": texto}


@router.post("/mis-mascotas/{mascota_id}/recetas/{receta_id}/reposicion", status_code=201, dependencies=[Depends(limitar_pedidos)])
def pedir_reposicion(mascota_id: UUID, receta_id: UUID, datos: PedidoReceta, usuario: dict = Depends(usuario_actual)):
    mid, rid = str(mascota_id), str(receta_id)
    _mi_vinculo(usuario["id"], mid)
    sb = sb_servicio()
    res = (
        sb.table("recetas").select("id, medicamento, dosis, atencion:atenciones(prestador_id, negocio:prestadores(nombre, estado))")
        .eq("id", rid).eq("mascota_id", mid).limit(1).execute().data
    )
    if not res or not res[0].get("atencion"):
        raise HTTPException(404, "No existe esa receta")
    r = res[0]
    pid = r["atencion"]["prestador_id"]
    negocio = r["atencion"].get("negocio") or {}
    if negocio.get("estado") != "aprobado":
        raise HTTPException(400, "Ese negocio no está recibiendo pedidos en Vete")
    if sb.table("pedidos_receta").select("id").eq("receta_id", rid).eq("estado", "pendiente").limit(1).execute().data:
        raise HTTPException(409, "Ya hay un pedido pendiente para esta receta")
    mascota = sb.table("mascotas").select("nombre").eq("id", mid).limit(1).execute().data[0]["nombre"]
    pedido = sb.table("pedidos_receta").insert({
        "receta_id": rid, "mascota_id": mid, "prestador_id": pid, "usuario_id": usuario["id"],
        "mensaje": (datos.mensaje or "").strip() or None,
    }).execute().data[0]
    quien = usuario.get("nombre") or usuario.get("email") or "Un tutor"
    avisar_miembros(
        pid, ["titular", "profesional"], "pedido_receta_negocio",
        f"Pedido de reposición: {r['medicamento']} para {mascota}",
        f"{quien} pide reponer {r['medicamento']} para {mascota}."
        + (f" Mensaje: {pedido['mensaje']}" if pedido.get("mensaje") else ""),
        {"pedido_id": pedido["id"], "mascota": mascota, "negocio": negocio.get("nombre"),
         "link": f"{config().frontend_url}/negocio/{pid}?ver=recetas"},
    )
    return pedido


@router.delete("/mis-mascotas/{mascota_id}/reposiciones/{pedido_id}")
def cancelar_pedido(mascota_id: UUID, pedido_id: UUID, usuario: dict = Depends(usuario_actual)):
    mid = str(mascota_id)
    _mi_vinculo(usuario["id"], mid)
    res = (
        sb_servicio().table("pedidos_receta").update({"estado": "cancelado"})
        .eq("id", str(pedido_id)).eq("mascota_id", mid).eq("estado", "pendiente").execute().data
    )
    if not res:
        raise HTTPException(400, "Ese pedido ya no se puede cancelar")
    return {"ok": True}


@router.get("/prestadores/{prestador_id}/reposiciones")
def pedidos_del_negocio(
    prestador_id: UUID,
    estado: Literal["pendiente", "respondidos"] = Query(default="pendiente"),
    usuario: dict = Depends(usuario_actual),
):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, TODOS_LOS_ROLES)
    q = (
        sb_servicio().table("pedidos_receta")
        .select("id, estado, mensaje, respuesta, respondido_en, creado_en, mascota_id, "
                "receta:recetas(medicamento, presentacion, dosis, frecuencia, duracion_dias, atencion:atenciones(fecha)), "
                "mascota:mascotas(nombre, especie), usuario:usuarios!pedidos_receta_usuario_id_fkey(nombre, email, telefono)")
        .eq("prestador_id", pid)
    )
    q = q.eq("estado", "pendiente") if estado == "pendiente" else q.in_("estado", ["aprobado", "rechazado"])
    return q.order("creado_en", desc=estado != "pendiente").limit(200).execute().data


@router.post("/prestadores/{prestador_id}/reposiciones/{pedido_id}")
def responder_pedido(prestador_id: UUID, pedido_id: UUID, datos: RespuestaPedido, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, CLINICOS)
    sb = sb_servicio()
    res = (
        sb.table("pedidos_receta").update({
            "estado": datos.estado,
            "respuesta": (datos.respuesta or "").strip() or None,
            "respondido_por": usuario["id"],
            "respondido_en": datetime.now(timezone.utc).isoformat(),
        }).eq("id", str(pedido_id)).eq("prestador_id", pid).eq("estado", "pendiente").execute().data
    )
    if not res:
        raise HTTPException(400, "Ese pedido ya fue respondido o cancelado")
    p = res[0]
    info = (
        sb.table("pedidos_receta").select("receta:recetas(medicamento), mascota:mascotas(nombre), negocio:prestadores(nombre)")
        .eq("id", p["id"]).limit(1).execute().data[0]
    )
    med = (info.get("receta") or {}).get("medicamento", "el medicamento")
    mascota = (info.get("mascota") or {}).get("nombre", "tu mascota")
    negocio = (info.get("negocio") or {}).get("nombre", "La veterinaria")
    if datos.estado == "aprobado":
        asunto = f"{negocio} aprobó la reposición de {med}"
        cuerpo = f"La reposición de {med} para {mascota} está aprobada."
    else:
        asunto = f"{negocio} respondió tu pedido de {med}"
        cuerpo = f"{negocio} no pudo aprobar la reposición de {med} para {mascota}."
    if p.get("respuesta"):
        cuerpo += f" Mensaje: {p['respuesta']}"
    avisar_usuario(p["usuario_id"], "pedido_receta_respuesta", asunto, cuerpo, {
        "pedido_id": p["id"], "mascota": mascota, "negocio": negocio,
        "link": f"{config().frontend_url}/mascota/{p['mascota_id']}?ver=historia",
    })
    return {"ok": True}
