import re
import uuid
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, model_validator

from archivos import MAX_BYTES, borrar, info, link_de_subida, links_firmados
from avisos import ZONA, avisar_miembros, avisar_usuario
from config import config
from deps import TODOS_LOS_ROLES, Limitador, exigir_rol, rol_en_prestador, usuario_actual
from supabase_cliente import sb_servicio

router = APIRouter(tags=["mensajes"])

limitar_mensajes = Limitador(40, 60, "Mandaste muchos mensajes seguidos. Esperá un momento")
limitar_fotos = Limitador(30, 3600, "Subiste muchas fotos seguidas. Probá más tarde")
TIPOS_CHAT = Literal["estadia", "turno"]
CUIDADORES = {"paseador", "guarderia"}
DIAS_ABIERTO_DESPUES = 7
MAX_MENSAJES = 1000
MIME_FOTOS = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}
MINUTOS_ENTRE_AVISOS = 30


def _hoy() -> date:
    return datetime.now(ZONA).date()


def _tutores_activos(mascota_id: str) -> set[str]:
    return {
        f["usuario_id"] for f in
        sb_servicio().table("mascota_tutores").select("usuario_id")
        .eq("mascota_id", mascota_id).eq("estado", "activo").execute().data
        if f.get("usuario_id")
    }


def conversacion(usuario: dict, tipo: str, ref_id: str) -> dict:
    sb = sb_servicio()
    if tipo == "estadia":
        res = (
            sb.table("estadias")
            .select("id, prestador_id, mascota_id, usuario_id, estado, desde, hasta, "
                    "mascota:mascotas(nombre), servicio:servicios(nombre), negocio:prestadores(nombre)")
            .eq("id", ref_id).limit(1).execute().data
        )
        if not res:
            raise HTTPException(404, "No encontramos esa conversación")
        r = res[0]
        abierta = r["estado"] in ("pedida", "confirmada") or (
            r["estado"] == "finalizada" and date.fromisoformat(r["hasta"]) >= _hoy() - timedelta(days=DIAS_ABIERTO_DESPUES)
        )
        tutor_principal = r.get("usuario_id")
        detalle = f"{(r.get('servicio') or {}).get('nombre') or 'Estadía'} · {date.fromisoformat(r['desde']).strftime('%d/%m')} al {date.fromisoformat(r['hasta']).strftime('%d/%m')}"
    else:
        res = (
            sb.table("turnos")
            .select("id, prestador_id, mascota_id, creado_por, estado, inicio, fin, "
                    "mascota:mascotas(nombre), servicio:servicios(nombre), negocio:prestadores(nombre, tipo)")
            .eq("id", ref_id).limit(1).execute().data
        )
        if not res or (res[0].get("negocio") or {}).get("tipo") not in CUIDADORES:
            raise HTTPException(404, "No encontramos esa conversación")
        r = res[0]
        fin = datetime.fromisoformat(r["fin"])
        abierta = r["estado"] in ("pedido", "confirmado") or (
            r["estado"] == "atendido" and fin >= datetime.now(timezone.utc) - timedelta(days=DIAS_ABIERTO_DESPUES)
        )
        tutor_principal = r.get("creado_por")
        inicio = datetime.fromisoformat(r["inicio"]).astimezone(ZONA)
        detalle = f"{(r.get('servicio') or {}).get('nombre') or 'Turno'} · {inicio.strftime('%d/%m %H:%M')}"

    pid = r["prestador_id"]
    tutores = _tutores_activos(r["mascota_id"])
    if rol_en_prestador(usuario["id"], pid):
        lado = "negocio"
    elif usuario["id"] in tutores:
        lado = "tutor"
    else:
        raise HTTPException(404, "No encontramos esa conversación")
    destino_tutor = tutor_principal if tutor_principal in tutores else next(iter(sorted(tutores)), None)
    return {
        "tipo": tipo,
        "id": ref_id,
        "prestador_id": pid,
        "lado": lado,
        "abierta": abierta,
        "mascota": (r.get("mascota") or {}).get("nombre"),
        "negocio": (r.get("negocio") or {}).get("nombre"),
        "detalle": detalle,
        "tutor_destino": destino_tutor,
    }


def _columna(tipo: str) -> str:
    return "estadia_id" if tipo == "estadia" else "turno_id"


def _con_fotos(mensajes: list[dict]) -> list[dict]:
    links = links_firmados([m.get("foto_ruta") for m in mensajes])
    for m in mensajes:
        m["foto"] = links.get(m.pop("foto_ruta", None) or "")
    return mensajes


@router.get("/chats/{tipo}/{ref_id}")
def leer(tipo: TIPOS_CHAT, ref_id: UUID, desde: datetime | None = None, usuario: dict = Depends(usuario_actual)):
    conv = conversacion(usuario, tipo, str(ref_id))
    col = _columna(tipo)
    q = (
        sb_servicio().table("mensajes")
        .select("id, lado, texto, foto_ruta, leido_en, creado_en, autor:usuarios(nombre)")
        .eq(col, conv["id"])
    )
    if desde:
        q = q.gt("creado_en", desde.isoformat())
    mensajes = q.order("creado_en").limit(MAX_MENSAJES).execute().data
    otro = "negocio" if conv["lado"] == "tutor" else "tutor"
    if any(m["lado"] == otro and not m["leido_en"] for m in mensajes):
        sb_servicio().table("mensajes").update({"leido_en": datetime.now(timezone.utc).isoformat()}).eq(col, conv["id"]).eq(
            "lado", otro
        ).is_("leido_en", "null").execute()
    for m in mensajes:
        autor = m.pop("autor", None)
        nombre = autor.get("nombre") if isinstance(autor, dict) else None
        m["autor"] = (nombre or "").split(" ")[0] or None
        m["mio"] = m["lado"] == conv["lado"]
    conv.pop("tutor_destino", None)
    return {**conv, "mensajes": _con_fotos(mensajes)}


class PedidoFoto(BaseModel):
    mime: str = Field(max_length=60)
    bytes: int = Field(gt=0)


@router.post("/chats/{tipo}/{ref_id}/subida", dependencies=[Depends(limitar_fotos)])
def pedir_subida(tipo: TIPOS_CHAT, ref_id: UUID, datos: PedidoFoto, usuario: dict = Depends(usuario_actual)):
    conv = conversacion(usuario, tipo, str(ref_id))
    if not conv["abierta"]:
        raise HTTPException(409, "Esta conversación ya está cerrada")
    if datos.mime not in MIME_FOTOS:
        raise HTTPException(400, "Solo se pueden mandar fotos (JPG, PNG o WebP)")
    if datos.bytes > MAX_BYTES:
        raise HTTPException(400, "La foto pesa más de 10 MB")
    ruta = f"chats/{tipo}/{conv['id']}/{uuid.uuid4()}.{MIME_FOTOS[datos.mime]}"
    return {"ruta": ruta, "url": link_de_subida(ruta)}


class NuevoMensaje(BaseModel):
    texto: str | None = Field(default=None, max_length=2000)
    foto_ruta: str | None = Field(default=None, max_length=200)

    @model_validator(mode="after")
    def revisar(self):
        self.texto = (self.texto or "").strip() or None
        if not self.texto and not self.foto_ruta:
            raise ValueError("El mensaje está vacío")
        return self


def _validar_foto(ruta: str, tipo: str, ref_id: str) -> None:
    if not re.fullmatch(rf"chats/{tipo}/{ref_id}/[0-9a-f-]{{36}}\.(jpg|png|webp)", ruta):
        raise HTTPException(400, "Foto inválida")
    datos = info(ruta)
    if not datos:
        raise HTTPException(400, "La foto no terminó de subirse. Probá de nuevo")
    meta = datos.get("metadata") or {}
    tam = datos.get("size") or meta.get("size") or 0
    mime = datos.get("content_type") or meta.get("mimetype") or ""
    if tam > MAX_BYTES or mime not in MIME_FOTOS:
        borrar([ruta])
        raise HTTPException(400, "La foto no es válida")


def _avisar(conv: dict, usuario: dict, texto: str | None) -> None:
    destino = "negocio" if conv["lado"] == "tutor" else "tutor"
    clave = f"chat:{conv['tipo']}:{conv['id']}:{destino}"
    desde = (datetime.now(timezone.utc) - timedelta(minutes=MINUTOS_ENTRE_AVISOS)).isoformat()
    reciente = (
        sb_servicio().table("notificaciones").select("id")
        .eq("datos->>clave", clave).gte("creado_en", desde).limit(1).execute().data
    )
    if reciente:
        return
    quien = (usuario.get("nombre") or "").split(" ")[0] or ("el tutor" if conv["lado"] == "tutor" else conv["negocio"])
    resumen = (texto or "Te mandó una foto.")[:200]
    datos = {"clave": clave, "link": f"{config().frontend_url}/chat/{conv['tipo']}/{conv['id']}"}
    if destino == "negocio":
        avisar_miembros(
            conv["prestador_id"], sorted(TODOS_LOS_ROLES), "chat_mensaje",
            f"Mensaje sobre {conv['mascota']}", f"{quien} escribió ({conv['detalle']}): {resumen}", datos,
        )
    elif conv.get("tutor_destino"):
        avisar_usuario(
            conv["tutor_destino"], "chat_mensaje",
            f"{conv['negocio']} te escribió sobre {conv['mascota']}", f"{conv['detalle']}: {resumen}", datos,
        )


@router.post("/chats/{tipo}/{ref_id}", status_code=201, dependencies=[Depends(limitar_mensajes)])
def mandar(tipo: TIPOS_CHAT, ref_id: UUID, datos: NuevoMensaje, usuario: dict = Depends(usuario_actual)):
    conv = conversacion(usuario, tipo, str(ref_id))
    if not conv["abierta"]:
        raise HTTPException(409, "Esta conversación ya está cerrada")
    col = _columna(tipo)
    cantidad = sb_servicio().table("mensajes").select("id", count="exact").eq(col, conv["id"]).execute().count or 0
    if cantidad >= MAX_MENSAJES:
        raise HTTPException(409, "La conversación llegó al máximo de mensajes")
    if datos.foto_ruta:
        _validar_foto(datos.foto_ruta, tipo, conv["id"])
    fila = sb_servicio().table("mensajes").insert({
        "prestador_id": conv["prestador_id"],
        col: conv["id"],
        "autor_id": usuario["id"],
        "lado": conv["lado"],
        "texto": datos.texto,
        "foto_ruta": datos.foto_ruta,
    }).execute().data[0]
    _avisar(conv, usuario, datos.texto)
    salida = {**fila, "mio": True, "autor": (usuario.get("nombre") or "").split(" ")[0] or None}
    return _con_fotos([salida])[0]


def _contar(filas: list[dict]) -> dict[str, int]:
    cuenta: dict[str, int] = defaultdict(int)
    for f in filas:
        clave = f"estadia:{f['estadia_id']}" if f.get("estadia_id") else f"turno:{f['turno_id']}"
        cuenta[clave] += 1
    return dict(cuenta)


@router.get("/mis-chats/no-leidos")
def no_leidos_tutor(usuario: dict = Depends(usuario_actual)):
    sb = sb_servicio()
    mascotas = [
        f["mascota_id"] for f in
        sb.table("mascota_tutores").select("mascota_id").eq("usuario_id", usuario["id"]).eq("estado", "activo").execute().data
    ]
    if not mascotas:
        return {}
    estadias = [e["id"] for e in sb.table("estadias").select("id").in_("mascota_id", mascotas).execute().data]
    desde = (datetime.now(timezone.utc) - timedelta(days=60)).isoformat()
    turnos = [t["id"] for t in sb.table("turnos").select("id").in_("mascota_id", mascotas).gte("inicio", desde).execute().data]
    filas: list[dict] = []
    if estadias:
        filas += (
            sb.table("mensajes").select("estadia_id, turno_id")
            .in_("estadia_id", estadias).eq("lado", "negocio").is_("leido_en", "null").limit(2000).execute().data
        )
    if turnos:
        filas += (
            sb.table("mensajes").select("estadia_id, turno_id")
            .in_("turno_id", turnos).eq("lado", "negocio").is_("leido_en", "null").limit(2000).execute().data
        )
    return _contar(filas)


@router.get("/prestadores/{prestador_id}/chats/no-leidos")
def no_leidos_negocio(prestador_id: UUID, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, TODOS_LOS_ROLES)
    filas = (
        sb_servicio().table("mensajes").select("estadia_id, turno_id")
        .eq("prestador_id", pid).eq("lado", "tutor").is_("leido_en", "null").limit(5000).execute().data
    )
    return _contar(filas)
