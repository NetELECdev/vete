import re
import uuid
from datetime import date
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field, model_validator

from archivos import MAX_BYTES, borrar, copiar, info, link_de_subida, links_firmados
from avisos import avisar_miembros, avisar_usuario
from config import config
from deps import TODOS_LOS_ROLES, Limitador, exigir_rol, limitar_publico, rol_en_prestador, usuario_actual
from routers.calificaciones import antecedentes
from routers.pedidos import _error_vete
from supabase_cliente import sb_servicio

router = APIRouter(tags=["adopciones"])

limitar_solicitudes = Limitador(10, 3600, "Mandaste muchas solicitudes seguidas. Probá más tarde")
limitar_fotos = Limitador(60, 3600, "Subiste muchas fotos seguidas. Probá más tarde")
GESTIONAN = {"titular", "recepcion"}
MAX_FOTOS = 6
MAX_PUBLICADAS = 200
MAX_SOLICITUDES_ACTIVAS = 5
ACTIVAS = ["enviada", "en_charla", "aprobada"]
MIME_FOTO = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}
CAMPOS = (
    "id, prestador_id, nombre, especie, sexo, tamano, fecha_nacimiento, castrada, vacunada, desparasitada, "
    "descripcion, requisitos, fotos, estado, adoptada_en, creado_en"
)
Especie = Literal["perro", "gato", "ave", "conejo", "roedor", "reptil", "otro"]
Tamano = Literal["chico", "mediano", "grande"]


def _con_fotos(filas: list[dict]) -> list[dict]:
    links = links_firmados([r for f in filas for r in (f.get("fotos") or [])])
    for f in filas:
        f["fotos_ruta"] = list(f.get("fotos") or [])
        f["fotos"] = [links[r] for r in f["fotos_ruta"] if r in links]
    return filas


def _publica(f: dict) -> dict:
    f.pop("fotos_ruta", None)
    return f


@router.get("/publico/adopciones", dependencies=[Depends(limitar_publico)])
def buscar(
    response: Response,
    especie: Especie | None = None,
    tamano: Tamano | None = None,
    sexo: Literal["macho", "hembra"] | None = None,
    prestador_id: UUID | None = None,
):
    q = (
        sb_servicio().table("adopciones")
        .select(f"{CAMPOS}, refugio:prestadores(id, nombre, tipo, localidad, provincia, estado, es_prueba)")
        .in_("estado", ["disponible", "reservada"])
    )
    if especie:
        q = q.eq("especie", especie)
    if tamano:
        q = q.eq("tamano", tamano)
    if sexo:
        q = q.eq("sexo", sexo)
    if prestador_id:
        q = q.eq("prestador_id", str(prestador_id))
    filas = [f for f in q.order("creado_en", desc=True).limit(200).execute().data if (f.get("refugio") or {}).get("estado") == "aprobado"]
    response.headers["Cache-Control"] = "public, max-age=60"
    return [_publica(f) for f in _con_fotos(filas)]


@router.get("/publico/adopciones/{adopcion_id}", dependencies=[Depends(limitar_publico)])
def ver(adopcion_id: UUID, response: Response):
    res = (
        sb_servicio().table("adopciones")
        .select(f"{CAMPOS}, refugio:prestadores(id, nombre, tipo, direccion, localidad, provincia, telefono, estado, es_prueba)")
        .eq("id", str(adopcion_id)).neq("estado", "pausada").limit(1).execute().data
    )
    if not res or (res[0].get("refugio") or {}).get("estado") != "aprobado":
        raise HTTPException(404, "No encontramos esa publicación")
    response.headers["Cache-Control"] = "public, max-age=60"
    return _publica(_con_fotos(res)[0])


def _adopcion(aid: str, pid: str | None = None) -> dict:
    q = sb_servicio().table("adopciones").select(f"{CAMPOS}, refugio:prestadores(id, nombre, telefono, estado)").eq("id", aid)
    if pid:
        q = q.eq("prestador_id", pid)
    res = q.limit(1).execute().data
    if not res:
        raise HTTPException(404, "No encontramos esa publicación")
    return res[0]


class Solicitud(BaseModel):
    mensaje: str = Field(min_length=10, max_length=2000)
    vivienda: Literal["casa", "departamento", "campo", "otro"]
    patio: bool = False
    chicos: bool = False
    otras_mascotas: str | None = Field(default=None, max_length=300)
    telefono: str | None = Field(default=None, max_length=30)
    comparte_antecedentes: bool = False

    @model_validator(mode="after")
    def limpiar(self):
        self.mensaje = self.mensaje.strip()
        if len(self.mensaje) < 10:
            raise ValueError("Contanos un poco más")
        self.otras_mascotas = (self.otras_mascotas or "").strip() or None
        self.telefono = (self.telefono or "").strip() or None
        return self


@router.post("/adopciones/{adopcion_id}/solicitar", status_code=201, dependencies=[Depends(limitar_solicitudes)])
def solicitar(adopcion_id: UUID, datos: Solicitud, usuario: dict = Depends(usuario_actual)):
    adop = _adopcion(str(adopcion_id))
    if adop["estado"] != "disponible" or (adop.get("refugio") or {}).get("estado") != "aprobado":
        raise HTTPException(409, "Esta mascota no está recibiendo solicitudes ahora")
    if rol_en_prestador(usuario["id"], adop["prestador_id"]):
        raise HTTPException(409, "Sos parte de este refugio: no hace falta que mandes una solicitud")
    sb = sb_servicio()
    activas = (
        sb.table("adopcion_solicitudes").select("id, adopcion_id")
        .eq("usuario_id", usuario["id"]).in_("estado", ACTIVAS).execute().data
    )
    if any(s["adopcion_id"] == adop["id"] for s in activas):
        raise HTTPException(409, "Ya mandaste una solicitud para esta mascota")
    if len(activas) >= MAX_SOLICITUDES_ACTIVAS:
        raise HTTPException(409, "Tenés varias solicitudes abiertas. Esperá respuesta o cancelá alguna")
    try:
        fila = sb.table("adopcion_solicitudes").insert({
            "adopcion_id": adop["id"],
            "usuario_id": usuario["id"],
            **datos.model_dump(),
        }).execute().data[0]
    except Exception as e:
        if "adopcion_solicitudes_activa_uq" in str(e):
            raise HTTPException(409, "Ya mandaste una solicitud para esta mascota")
        raise
    quien = usuario.get("nombre") or usuario.get("email") or "Alguien"
    avisar_miembros(
        adop["prestador_id"], ["titular", "recepcion"], "adopcion_solicitud",
        f"Quieren adoptar a {adop['nombre']}",
        f"{quien} mandó una solicitud para adoptar a {adop['nombre']}. Vive en {datos.vivienda}"
        f"{', con patio' if datos.patio else ''}{', con chicos' if datos.chicos else ''}.",
        {"adopcion_id": adop["id"], "link": f"{config().frontend_url}/negocio/{adop['prestador_id']}?ver=adopciones"},
    )
    return fila


@router.get("/mis-solicitudes-adopcion")
def mis_solicitudes(usuario: dict = Depends(usuario_actual)):
    filas = (
        sb_servicio().table("adopcion_solicitudes")
        .select("id, estado, respuesta, creado_en, adopcion:adopciones(id, nombre, especie, fotos, estado, mascota_id, adoptado_por, "
                "refugio:prestadores(id, nombre, telefono))")
        .eq("usuario_id", usuario["id"]).order("creado_en", desc=True).limit(30).execute().data
    )
    adops = [f["adopcion"] for f in filas if f.get("adopcion")]
    _con_fotos(adops)
    for f in filas:
        a = f.get("adopcion") or {}
        a.pop("fotos_ruta", None)
        if a.get("adoptado_por") != usuario["id"]:
            a["mascota_id"] = None
        a.pop("adoptado_por", None)
        if f["estado"] not in ("en_charla", "aprobada") and a.get("refugio"):
            a["refugio"]["telefono"] = None
    return filas


@router.post("/mis-solicitudes-adopcion/{solicitud_id}/cancelar")
def cancelar_mia(solicitud_id: UUID, usuario: dict = Depends(usuario_actual)):
    sb = sb_servicio()
    res = (
        sb.table("adopcion_solicitudes").update({"estado": "cancelada"})
        .eq("id", str(solicitud_id)).eq("usuario_id", usuario["id"]).in_("estado", ["enviada", "en_charla"]).execute().data
    )
    if not res:
        raise HTTPException(409, "Esa solicitud ya no se puede cancelar")
    adop = sb.table("adopciones").select("id, nombre, prestador_id").eq("id", res[0]["adopcion_id"]).limit(1).execute().data
    if adop:
        quien = usuario.get("nombre") or usuario.get("email") or "La persona"
        avisar_miembros(
            adop[0]["prestador_id"], ["titular", "recepcion"], "adopcion_cancelada_negocio",
            f"Cancelaron una solicitud por {adop[0]['nombre']}",
            f"{quien} canceló su solicitud para adoptar a {adop[0]['nombre']}.",
            {"adopcion_id": adop[0]["id"], "link": f"{config().frontend_url}/negocio/{adop[0]['prestador_id']}?ver=adopciones"},
        )
    return {"ok": True}


@router.get("/prestadores/{prestador_id}/adopciones")
def del_refugio(
    prestador_id: UUID,
    vista: Literal["activas", "adoptadas"] = "activas",
    usuario: dict = Depends(usuario_actual),
):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, TODOS_LOS_ROLES)
    sb = sb_servicio()
    q = sb.table("adopciones").select(CAMPOS).eq("prestador_id", pid)
    if vista == "activas":
        q = q.neq("estado", "adoptada").order("creado_en", desc=True)
    else:
        q = q.eq("estado", "adoptada").order("adoptada_en", desc=True)
    filas = _con_fotos(q.limit(MAX_PUBLICADAS).execute().data)
    ids = [f["id"] for f in filas]
    cuenta: dict[str, int] = {}
    if ids:
        for s in sb.table("adopcion_solicitudes").select("adopcion_id").in_("adopcion_id", ids).in_("estado", ["enviada", "en_charla"]).execute().data:
            cuenta[s["adopcion_id"]] = cuenta.get(s["adopcion_id"], 0) + 1
    for f in filas:
        f["solicitudes"] = cuenta.get(f["id"], 0)
    return filas


class Publicacion(BaseModel):
    nombre: str = Field(min_length=1, max_length=60)
    especie: Especie
    sexo: Literal["macho", "hembra", "desconocido"] = "desconocido"
    tamano: Tamano | None = None
    fecha_nacimiento: date | None = None
    castrada: bool = False
    vacunada: bool = False
    desparasitada: bool = False
    descripcion: str | None = Field(default=None, max_length=2000)
    requisitos: str | None = Field(default=None, max_length=1000)
    estado: Literal["disponible", "reservada", "pausada"] = "disponible"

    @model_validator(mode="after")
    def limpiar(self):
        self.nombre = self.nombre.strip()
        if not self.nombre:
            raise ValueError("Falta el nombre")
        self.descripcion = (self.descripcion or "").strip() or None
        self.requisitos = (self.requisitos or "").strip() or None
        if self.fecha_nacimiento and self.fecha_nacimiento > date.today():
            raise ValueError("La fecha de nacimiento no puede ser futura")
        return self


def _datos(datos: Publicacion) -> dict:
    fila = datos.model_dump()
    fila["fecha_nacimiento"] = datos.fecha_nacimiento.isoformat() if datos.fecha_nacimiento else None
    return fila


def _una_del_refugio(pid: str, aid: str) -> dict:
    return _con_fotos([_adopcion(aid, pid)])[0]


@router.post("/prestadores/{prestador_id}/adopciones", status_code=201)
def publicar(prestador_id: UUID, datos: Publicacion, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, GESTIONAN)
    sb = sb_servicio()
    hay = sb.table("adopciones").select("id", count="exact").eq("prestador_id", pid).neq("estado", "adoptada").execute().count or 0
    if hay >= MAX_PUBLICADAS:
        raise HTTPException(409, f"Hay {MAX_PUBLICADAS} publicaciones activas. Pausá o borrá alguna")
    fila = sb.table("adopciones").insert({**_datos(datos), "prestador_id": pid, "creado_por": usuario["id"]}).execute().data[0]
    return _una_del_refugio(pid, fila["id"])


@router.put("/prestadores/{prestador_id}/adopciones/{adopcion_id}")
def editar(prestador_id: UUID, adopcion_id: UUID, datos: Publicacion, usuario: dict = Depends(usuario_actual)):
    pid, aid = str(prestador_id), str(adopcion_id)
    exigir_rol(usuario, pid, GESTIONAN)
    adop = _adopcion(aid, pid)
    if adop["estado"] == "adoptada":
        raise HTTPException(409, "Ya fue adoptada: no se puede cambiar")
    sb_servicio().table("adopciones").update(_datos(datos)).eq("id", aid).neq("estado", "adoptada").execute()
    return _una_del_refugio(pid, aid)


@router.delete("/prestadores/{prestador_id}/adopciones/{adopcion_id}")
def borrar_publicacion(prestador_id: UUID, adopcion_id: UUID, usuario: dict = Depends(usuario_actual)):
    pid, aid = str(prestador_id), str(adopcion_id)
    exigir_rol(usuario, pid, {"titular"})
    adop = _adopcion(aid, pid)
    if adop["estado"] == "adoptada":
        raise HTTPException(409, "Ya fue adoptada: queda en el historial")
    sb = sb_servicio()
    avisar = (
        sb.table("adopcion_solicitudes").select("usuario_id")
        .eq("adopcion_id", aid).in_("estado", ACTIVAS).execute().data
    )
    sb.table("adopciones").delete().eq("id", aid).execute()
    borrar(adop.get("fotos") or [])
    for s in avisar:
        avisar_usuario(
            s["usuario_id"], "adopcion_rechazada",
            f"{adop['nombre']} ya no está en adopción",
            f"El refugio sacó la publicación de {adop['nombre']}, así que tu solicitud quedó cerrada.",
            {"link": f"{config().frontend_url}/adopciones"},
        )
    return {"ok": True}


class PedidoFoto(BaseModel):
    mime: str = Field(max_length=60)
    bytes: int = Field(gt=0)


@router.post("/prestadores/{prestador_id}/adopciones/{adopcion_id}/fotos/subida", dependencies=[Depends(limitar_fotos)])
def pedir_subida(prestador_id: UUID, adopcion_id: UUID, datos: PedidoFoto, usuario: dict = Depends(usuario_actual)):
    pid, aid = str(prestador_id), str(adopcion_id)
    exigir_rol(usuario, pid, GESTIONAN)
    adop = _adopcion(aid, pid)
    if len(adop.get("fotos") or []) >= MAX_FOTOS:
        raise HTTPException(409, f"Se pueden subir hasta {MAX_FOTOS} fotos")
    if datos.mime not in MIME_FOTO:
        raise HTTPException(400, "Solo fotos JPG, PNG o WebP")
    if datos.bytes > MAX_BYTES:
        raise HTTPException(400, "La foto pesa más de 10 MB")
    ruta = f"adopciones/{aid}/{uuid.uuid4()}.{MIME_FOTO[datos.mime]}"
    return {"ruta": ruta, "url": link_de_subida(ruta)}


class Foto(BaseModel):
    ruta: str = Field(max_length=200)


@router.post("/prestadores/{prestador_id}/adopciones/{adopcion_id}/fotos")
def agregar_foto(prestador_id: UUID, adopcion_id: UUID, datos: Foto, usuario: dict = Depends(usuario_actual)):
    pid, aid = str(prestador_id), str(adopcion_id)
    exigir_rol(usuario, pid, GESTIONAN)
    adop = _adopcion(aid, pid)
    if not re.fullmatch(rf"adopciones/{aid}/[0-9a-f-]{{36}}\.(jpg|png|webp)", datos.ruta):
        raise HTTPException(400, "Foto inválida")
    meta = info(datos.ruta)
    if not meta:
        raise HTTPException(400, "La foto no terminó de subirse. Probá de nuevo")
    extra = meta.get("metadata") or {}
    tam = meta.get("size") or extra.get("size") or 0
    mime = meta.get("content_type") or extra.get("mimetype") or ""
    if tam > MAX_BYTES or mime not in MIME_FOTO:
        borrar([datos.ruta])
        raise HTTPException(400, "La foto no es válida")
    fotos = list(adop.get("fotos") or [])
    if datos.ruta not in fotos:
        if len(fotos) >= MAX_FOTOS:
            borrar([datos.ruta])
            raise HTTPException(409, f"Se pueden subir hasta {MAX_FOTOS} fotos")
        fotos.append(datos.ruta)
        sb_servicio().table("adopciones").update({"fotos": fotos}).eq("id", aid).execute()
    return _una_del_refugio(pid, aid)


@router.delete("/prestadores/{prestador_id}/adopciones/{adopcion_id}/fotos")
def quitar_foto(prestador_id: UUID, adopcion_id: UUID, ruta: str = Query(max_length=200), usuario: dict = Depends(usuario_actual)):
    pid, aid = str(prestador_id), str(adopcion_id)
    exigir_rol(usuario, pid, GESTIONAN)
    adop = _adopcion(aid, pid)
    fotos = list(adop.get("fotos") or [])
    if ruta not in fotos:
        raise HTTPException(404, "Esa foto no está en la publicación")
    fotos.remove(ruta)
    sb_servicio().table("adopciones").update({"fotos": fotos}).eq("id", aid).execute()
    borrar([ruta])
    return _una_del_refugio(pid, aid)


@router.get("/prestadores/{prestador_id}/adopciones/{adopcion_id}/solicitudes")
def solicitudes(prestador_id: UUID, adopcion_id: UUID, usuario: dict = Depends(usuario_actual)):
    pid, aid = str(prestador_id), str(adopcion_id)
    exigir_rol(usuario, pid, TODOS_LOS_ROLES)
    _adopcion(aid, pid)
    filas = (
        sb_servicio().table("adopcion_solicitudes")
        .select("id, usuario_id, mensaje, vivienda, patio, chicos, otras_mascotas, telefono, estado, respuesta, creado_en, "
                "comparte_antecedentes, persona:usuarios(nombre, email, telefono)")
        .eq("adopcion_id", aid).order("creado_en", desc=True).limit(100).execute().data
    )
    for f in filas:
        uid = f.pop("usuario_id", None)
        f["antecedentes"] = antecedentes(uid) if uid and f["comparte_antecedentes"] and f["estado"] in ("enviada", "en_charla") else None
    return filas


class Respuesta(BaseModel):
    estado: Literal["en_charla", "rechazada"]
    respuesta: str | None = Field(default=None, max_length=500)


TEXTOS = {
    "en_charla": (
        "El refugio quiere conocerte para adoptar a {nombre}",
        "{refugio} vio tu solicitud para adoptar a {nombre} y se va a comunicar con vos. Su teléfono: {telefono}.",
    ),
    "rechazada": (
        "Tu solicitud por {nombre} no avanzó",
        "{refugio} no puede seguir con tu solicitud para adoptar a {nombre}. Hay más mascotas esperando familia en Vete.",
    ),
}


@router.post("/prestadores/{prestador_id}/adopciones/{adopcion_id}/solicitudes/{solicitud_id}")
def responder(prestador_id: UUID, adopcion_id: UUID, solicitud_id: UUID, datos: Respuesta, usuario: dict = Depends(usuario_actual)):
    pid, aid, sid = str(prestador_id), str(adopcion_id), str(solicitud_id)
    exigir_rol(usuario, pid, GESTIONAN)
    adop = _adopcion(aid, pid)
    desde = ["enviada"] if datos.estado == "en_charla" else ["enviada", "en_charla"]
    respuesta = (datos.respuesta or "").strip() or None
    res = (
        sb_servicio().table("adopcion_solicitudes").update({"estado": datos.estado, "respuesta": respuesta})
        .eq("id", sid).eq("adopcion_id", aid).in_("estado", desde).execute().data
    )
    if not res:
        raise HTTPException(409, "La solicitud cambió mientras tanto. Recargá la lista")
    refugio = adop.get("refugio") or {}
    asunto, cuerpo = TEXTOS[datos.estado]
    valores = {"nombre": adop["nombre"], "refugio": refugio.get("nombre", "El refugio"), "telefono": refugio.get("telefono") or "lo ves en su ficha"}
    cuerpo = cuerpo.format(**valores) + (f" Mensaje: {respuesta}" if respuesta else "")
    avisar_usuario(
        res[0]["usuario_id"], f"adopcion_{datos.estado}", asunto.format(**valores), cuerpo,
        {"adopcion_id": aid, "link": f"{config().frontend_url}/inicio#adopciones"},
    )
    return res[0]


class Entrega(BaseModel):
    solicitud_id: UUID


@router.post("/prestadores/{prestador_id}/adopciones/{adopcion_id}/entregar")
def entregar(prestador_id: UUID, adopcion_id: UUID, datos: Entrega, usuario: dict = Depends(usuario_actual)):
    pid, aid, sid = str(prestador_id), str(adopcion_id), str(datos.solicitud_id)
    exigir_rol(usuario, pid, GESTIONAN)
    adop = _adopcion(aid, pid)
    sb = sb_servicio()
    otras = (
        sb.table("adopcion_solicitudes").select("id, usuario_id")
        .eq("adopcion_id", aid).neq("id", sid).in_("estado", ACTIVAS).execute().data
    )
    try:
        mid = sb.rpc("entregar_adopcion", {"p_adopcion": aid, "p_solicitud": sid}).execute().data
    except Exception as e:
        error = _error_vete(e)
        if error:
            raise error
        raise
    fotos = adop.get("fotos") or []
    if fotos:
        destino = f"mascotas/{mid}/foto/{uuid.uuid4()}.{fotos[0].rsplit('.', 1)[-1]}"
        if copiar(fotos[0], destino):
            sb.table("mascotas").update({"foto_url": destino}).eq("id", mid).execute()
    adoptante = sb.table("adopcion_solicitudes").select("usuario_id").eq("id", sid).limit(1).execute().data[0]["usuario_id"]
    refugio = (adop.get("refugio") or {}).get("nombre", "El refugio")
    avisar_usuario(
        adoptante, "adopcion_entregada",
        f"¡{adop['nombre']} ya es parte de tu familia!",
        f"{refugio} registró la adopción. {adop['nombre']} ya está en Mis mascotas: completá su ficha, sus vacunas y elegí su veterinaria.",
        {"adopcion_id": aid, "link": f"{config().frontend_url}/mascota/{mid}"},
    )
    for s in otras:
        avisar_usuario(
            s["usuario_id"], "adopcion_rechazada",
            f"{adop['nombre']} ya encontró familia",
            f"{refugio} entregó a {adop['nombre']} en adopción, así que tu solicitud quedó cerrada. Hay más mascotas esperando en Vete.",
            {"adopcion_id": aid, "link": f"{config().frontend_url}/adopciones"},
        )
    return {"ok": True, "mascota_id": mid}
