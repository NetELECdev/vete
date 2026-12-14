import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field

from archivos import con_foto
from deps import Limitador, limitar_publico, usuario_actual
from routers.mascotas import _mi_vinculo
from supabase_cliente import sb_servicio

router = APIRouter(tags=["carnet"])

limitar_links = Limitador(30, 3600, "Creaste muchos links seguidos. Probá más tarde")
MAX_LINKS_ACTIVOS = 10
PUEDEN_COMPARTIR = {"titular", "familiar"}


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _carnet(mid: str, incluir_contacto: bool) -> dict:
    sb = sb_servicio()
    m = (
        sb.table("mascotas")
        .select("nombre, especie, raza, sexo, fecha_nacimiento, nacimiento_aproximado, castrada, microchip, color, senas, foto_url, fallecida_en")
        .eq("id", mid).limit(1).execute().data
    )
    if not m:
        raise HTTPException(404, "No encontramos esa mascota")
    mascota = con_foto(m)[0]
    peso = (
        sb.table("mediciones").select("valor, medido_en").eq("mascota_id", mid).eq("tipo", "peso")
        .order("medido_en", desc=True).limit(1).execute().data
    )
    condiciones = (
        sb.table("condiciones").select("tipo, descripcion").eq("mascota_id", mid).eq("activa", True)
        .order("creado_en", desc=True).limit(30).execute().data
    )
    preventivos = (
        sb.table("preventivos")
        .select("tipo, producto, lote, aplicada_en, proxima_en, prestador_id, negocio:prestadores(nombre, localidad)")
        .eq("mascota_id", mid).order("aplicada_en", desc=True).limit(200).execute().data
    )
    for p in preventivos:
        p["cargada_por_tutor"] = p.pop("prestador_id") is None
    contacto = None
    if incluir_contacto:
        t = (
            sb.table("mascota_tutores").select("usuario:usuarios!mascota_tutores_usuario_id_fkey(nombre, telefono)")
            .eq("mascota_id", mid).eq("rol", "titular").eq("estado", "activo").limit(1).execute().data
        )
        u = (t[0].get("usuario") if t else None) or {}
        if u.get("nombre") or u.get("telefono"):
            contacto = {"nombre": u.get("nombre"), "telefono": u.get("telefono")}
    return {
        "mascota": mascota,
        "peso": {"kg": float(peso[0]["valor"]), "fecha": peso[0]["medido_en"]} if peso and peso[0].get("valor") is not None else None,
        "condiciones": condiciones,
        "preventivos": preventivos,
        "contacto": contacto,
        "generado_en": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/mis-mascotas/{mascota_id}/carnet")
def mi_carnet(mascota_id: UUID, contacto: bool = Query(default=True), usuario: dict = Depends(usuario_actual)):
    mid = str(mascota_id)
    _mi_vinculo(usuario["id"], mid)
    return _carnet(mid, contacto)


def _links(mid: str) -> list[dict]:
    filas = (
        sb_servicio().table("carnet_links")
        .select("id, etiqueta, incluir_contacto, vence_en, revocado_en, vistas, ultima_vista_en, creado_en, creador:usuarios(nombre)")
        .eq("mascota_id", mid).order("creado_en", desc=True).limit(30).execute().data
    )
    ahora = datetime.now(timezone.utc)
    for f in filas:
        f["activo"] = f["revocado_en"] is None and datetime.fromisoformat(f["vence_en"]) > ahora
    return filas


@router.get("/mis-mascotas/{mascota_id}/carnet/links")
def ver_links(mascota_id: UUID, usuario: dict = Depends(usuario_actual)):
    mid = str(mascota_id)
    _mi_vinculo(usuario["id"], mid)
    return _links(mid)


class NuevoLink(BaseModel):
    etiqueta: str | None = Field(default=None, max_length=60)
    dias: Literal[1, 7, 30, 365] = 7
    incluir_contacto: bool = False


@router.post("/mis-mascotas/{mascota_id}/carnet/links", status_code=201, dependencies=[Depends(limitar_links)])
def crear_link(mascota_id: UUID, datos: NuevoLink, usuario: dict = Depends(usuario_actual)):
    mid = str(mascota_id)
    if _mi_vinculo(usuario["id"], mid)["rol"] not in PUEDEN_COMPARTIR:
        raise HTTPException(403, "Solo la familia de la mascota puede compartir el carnet")
    activos = [l for l in _links(mid) if l["activo"]]
    if len(activos) >= MAX_LINKS_ACTIVOS:
        raise HTTPException(409, f"Hay {MAX_LINKS_ACTIVOS} links activos. Anulá alguno antes de crear otro")
    token = secrets.token_urlsafe(24)
    fila = sb_servicio().table("carnet_links").insert({
        "mascota_id": mid,
        "token_hash": _hash(token),
        "etiqueta": (datos.etiqueta or "").strip() or None,
        "incluir_contacto": datos.incluir_contacto,
        "creado_por": usuario["id"],
        "vence_en": (datetime.now(timezone.utc) + timedelta(days=datos.dias)).isoformat(),
    }).execute().data[0]
    return {"id": fila["id"], "token": token, "vence_en": fila["vence_en"]}


@router.delete("/mis-mascotas/{mascota_id}/carnet/links/{link_id}")
def anular_link(mascota_id: UUID, link_id: UUID, usuario: dict = Depends(usuario_actual)):
    mid = str(mascota_id)
    rol = _mi_vinculo(usuario["id"], mid)["rol"]
    sb = sb_servicio()
    res = sb.table("carnet_links").select("id, creado_por").eq("id", str(link_id)).eq("mascota_id", mid).limit(1).execute().data
    if not res:
        raise HTTPException(404, "No encontramos ese link")
    if rol != "titular" and res[0]["creado_por"] != usuario["id"]:
        raise HTTPException(403, "Solo quien lo creó o el titular pueden anularlo")
    sb.table("carnet_links").update({"revocado_en": datetime.now(timezone.utc).isoformat()}).eq("id", str(link_id)).is_("revocado_en", "null").execute()
    return _links(mid)


@router.get("/publico/carnet/{token}", dependencies=[Depends(limitar_publico)])
def carnet_publico(token: str, response: Response):
    if not 20 <= len(token) <= 100:
        raise HTTPException(404, "El link no es válido")
    sb = sb_servicio()
    link_id = sb.rpc("ver_carnet_link", {"p_token_hash": _hash(token)}).execute().data
    if not link_id:
        raise HTTPException(404, "El link venció o lo anularon. Pedile uno nuevo a la familia de la mascota")
    link = sb.table("carnet_links").select("mascota_id, incluir_contacto, vence_en").eq("id", link_id).limit(1).execute().data[0]
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Robots-Tag"] = "noindex"
    return {**_carnet(link["mascota_id"], link["incluir_contacto"]), "vence_en": link["vence_en"]}
