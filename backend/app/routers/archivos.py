import re
import uuid
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from archivos import MAX_BYTES, TIPOS_MIME, borrar, info, link_de_subida
from deps import TODOS_LOS_ROLES, Limitador, exigir_rol, usuario_actual
from routers.pacientes import paciente_del_prestador
from supabase_cliente import sb_servicio

router = APIRouter(prefix="/archivos", tags=["archivos"])

limitar_subidas = Limitador(60, 3600, "Subiste muchos archivos seguidos. Probá más tarde")

CLINICOS = {"titular", "profesional"}
TipoAdjunto = Literal["estudio", "resultado", "foto", "receta", "factura", "otro"]


class PedidoSubida(BaseModel):
    mascota_id: UUID
    destino: Literal["foto", "adjunto"]
    prestador_id: UUID | None = None
    mime: str = Field(max_length=60)
    bytes: int = Field(gt=0)


class Confirmacion(BaseModel):
    ruta: str = Field(max_length=200)
    prestador_id: UUID | None = None
    atencion_id: UUID | None = None
    nombre: str = Field(min_length=1, max_length=120)
    tipo: TipoAdjunto = "estudio"


def _permiso(usuario: dict, mid: str, destino: str, prestador_id: UUID | None) -> str | None:
    if prestador_id:
        pid = str(prestador_id)
        exigir_rol(usuario, pid, CLINICOS if destino == "adjunto" else TODOS_LOS_ROLES)
        paciente_del_prestador(pid, mid)
        return pid
    res = (
        sb_servicio().table("mascota_tutores").select("rol")
        .eq("mascota_id", mid).eq("usuario_id", usuario["id"]).eq("estado", "activo").limit(1).execute().data
    )
    if not res:
        raise HTTPException(404, "No encontramos esa mascota entre las tuyas")
    if destino == "foto" and res[0]["rol"] != "titular":
        raise HTTPException(403, "Solo el titular puede cambiar la foto")
    return None


@router.post("/subida", dependencies=[Depends(limitar_subidas)])
def pedir_subida(datos: PedidoSubida, usuario: dict = Depends(usuario_actual)):
    mid = str(datos.mascota_id)
    if datos.mime not in TIPOS_MIME:
        raise HTTPException(400, "Solo se pueden subir fotos (JPG, PNG, WebP) o PDF")
    if datos.destino == "foto" and not datos.mime.startswith("image/"):
        raise HTTPException(400, "La foto tiene que ser una imagen")
    if datos.bytes > MAX_BYTES:
        raise HTTPException(400, "El archivo pesa más de 10 MB")
    _permiso(usuario, mid, datos.destino, datos.prestador_id)
    carpeta = "foto" if datos.destino == "foto" else "adjuntos"
    ruta = f"mascotas/{mid}/{carpeta}/{uuid.uuid4()}.{TIPOS_MIME[datos.mime]}"
    return {"ruta": ruta, "url": link_de_subida(ruta)}


def _validar_ruta(ruta: str, mid: str, carpeta: str) -> dict:
    if not re.fullmatch(rf"mascotas/{mid}/{carpeta}/[0-9a-f-]{{36}}\.(jpg|png|webp|pdf)", ruta):
        raise HTTPException(400, "Archivo inválido")
    datos = info(ruta)
    if not datos:
        raise HTTPException(400, "El archivo no terminó de subirse. Probá de nuevo")
    meta = datos.get("metadata") or {}
    tam = datos.get("size") or meta.get("size") or 0
    mime = datos.get("content_type") or meta.get("mimetype") or ""
    if tam > MAX_BYTES or mime not in TIPOS_MIME:
        borrar([ruta])
        raise HTTPException(400, "El archivo no es válido")
    return {"bytes": tam, "mime": mime}


@router.post("/mascotas/{mascota_id}/foto")
def confirmar_foto(mascota_id: UUID, datos: Confirmacion, usuario: dict = Depends(usuario_actual)):
    mid = str(mascota_id)
    _permiso(usuario, mid, "foto", datos.prestador_id)
    _validar_ruta(datos.ruta, mid, "foto")
    sb = sb_servicio()
    anterior = sb.table("mascotas").select("foto_url").eq("id", mid).limit(1).execute().data[0].get("foto_url")
    sb.table("mascotas").update({"foto_url": datos.ruta}).eq("id", mid).execute()
    if anterior and anterior != datos.ruta:
        borrar([anterior])
    return {"ok": True}


@router.post("/mascotas/{mascota_id}/adjuntos", status_code=201)
def confirmar_adjunto(mascota_id: UUID, datos: Confirmacion, usuario: dict = Depends(usuario_actual)):
    mid = str(mascota_id)
    pid = _permiso(usuario, mid, "adjunto", datos.prestador_id)
    meta = _validar_ruta(datos.ruta, mid, "adjuntos")
    sb = sb_servicio()
    atencion_id = str(datos.atencion_id) if datos.atencion_id else None
    if atencion_id:
        q = sb.table("atenciones").select("id").eq("id", atencion_id).eq("mascota_id", mid)
        if pid:
            q = q.eq("prestador_id", pid)
        if not q.limit(1).execute().data:
            borrar([datos.ruta])
            raise HTTPException(400, "Esa atención no es de esta mascota")
    fila = sb.table("adjuntos").insert({
        "mascota_id": mid,
        "atencion_id": atencion_id,
        "tipo": datos.tipo,
        "nombre": datos.nombre.strip(),
        "ruta_storage": datos.ruta,
        "mime": meta["mime"],
        "bytes": meta["bytes"],
        "subido_por": usuario["id"],
    }).execute().data[0]
    fila.pop("ruta_storage", None)
    return fila


@router.delete("/adjuntos/{adjunto_id}")
def borrar_adjunto(adjunto_id: UUID, prestador_id: UUID | None = Query(default=None), usuario: dict = Depends(usuario_actual)):
    sb = sb_servicio()
    res = sb.table("adjuntos").select("id, mascota_id, ruta_storage, subido_por").eq("id", str(adjunto_id)).limit(1).execute().data
    if not res:
        raise HTTPException(404, "No existe ese archivo")
    a = res[0]
    _permiso(usuario, a["mascota_id"], "adjunto", prestador_id)
    if a["subido_por"] != usuario["id"]:
        raise HTTPException(403, "Solo quien lo subió lo puede borrar")
    sb.table("adjuntos").delete().eq("id", a["id"]).execute()
    borrar([a["ruta_storage"]])
    return {"ok": True}


def adjuntos_para_negocio(prestador_id: str, mascota_id: str) -> list[dict]:
    sb = sb_servicio()
    filas = (
        sb.table("adjuntos")
        .select("id, atencion_id, tipo, nombre, mime, bytes, creado_en, subido_por, ruta_storage, atencion:atenciones(prestador_id)")
        .eq("mascota_id", mascota_id).order("creado_en", desc=True).limit(200).execute().data
    )
    return [f for f in filas if not f.get("atencion") or f["atencion"].get("prestador_id") == prestador_id]


def adjuntos_para_tutor(mascota_id: str) -> list[dict]:
    return (
        sb_servicio().table("adjuntos")
        .select("id, atencion_id, tipo, nombre, mime, bytes, creado_en, subido_por, ruta_storage")
        .eq("mascota_id", mascota_id).order("creado_en", desc=True).limit(200).execute().data
    )
