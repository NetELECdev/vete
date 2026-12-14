import math
import re
import secrets
import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field, model_validator

from archivos import MAX_BYTES, borrar, con_foto, copiar, info, link_de_subida, links_firmados
from avisos import ZONA, avisar_usuario
from config import config
from deps import Limitador, limitar_publico, solo_admin, usuario_actual
from routers.mascotas import _mi_vinculo
from supabase_cliente import sb_servicio

router = APIRouter(tags=["perdidas"])

limitar_avisos = Limitador(10, 86400, "Publicaste muchos avisos hoy. Probá mañana")
limitar_contactos = Limitador(10, 3600, "Mandaste muchos mensajes seguidos. Probá más tarde")
limitar_hallazgos = Limitador(5, 3600, "Ya mandaste varios avisos. Si es urgente, llamá al teléfono de la chapita")
limitar_fotos = Limitador(40, 3600, "Subiste muchas fotos seguidas. Probá más tarde")
limitar_reportes = Limitador(10, 3600, "Mandaste muchos reportes seguidos")

MAX_FOTOS = 4
MAX_ACTIVOS = 5
DIAS_VISIBLE = 120
MIME_FOTO = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}
LETRAS_CODIGO = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
TELEFONO = r"^\+?[0-9 ()-]{6,20}$"
CAMPOS = (
    "id, usuario_id, mascota_id, tipo, especie, nombre, sexo, tamano, color, descripcion, fotos, zona, lat, lng, "
    "ocurrido_el, telefono, estado, resuelta_en, oculta_motivo, reportes, es_prueba, creado_en"
)
Especie = Literal["perro", "gato", "ave", "conejo", "roedor", "reptil", "otro"]


def _limpio(v: str | None) -> str | None:
    return (v or "").strip() or None


def _telefono(v: str | None) -> str | None:
    v = _limpio(v)
    if v and not re.fullmatch(TELEFONO, v):
        raise ValueError("El teléfono no parece válido")
    return v


def _redondear(v: float | None) -> float | None:
    return None if v is None else round(v, 3)


def _distancia_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _con_fotos(filas: list[dict]) -> list[dict]:
    links = links_firmados([r for f in filas for r in (f.get("fotos") or [])])
    for f in filas:
        f["fotos_ruta"] = list(f.get("fotos") or [])
        f["fotos"] = [links[r] for r in f["fotos_ruta"] if r in links]
    return filas


def _publica(f: dict, con_telefono: bool = False) -> dict:
    for c in ("fotos_ruta", "usuario_id", "mascota_id", "oculta_motivo", "reportes"):
        f.pop(c, None)
    if not con_telefono:
        f.pop("telefono", None)
    return f


# ---------- avisos públicos ----------


@router.get("/publico/perdidas", dependencies=[Depends(limitar_publico)])
def buscar(
    response: Response,
    tipo: Literal["perdida", "encontrada"] | None = None,
    especie: Especie | None = None,
    lat: float | None = Query(default=None, ge=-90, le=90),
    lng: float | None = Query(default=None, ge=-180, le=180),
    km: int = Query(default=25, ge=1, le=200),
):
    desde = (datetime.now(timezone.utc) - timedelta(days=DIAS_VISIBLE)).isoformat()
    q = sb_servicio().table("perdidas").select(CAMPOS).eq("estado", "activa").gte("creado_en", desde)
    if tipo:
        q = q.eq("tipo", tipo)
    if especie:
        q = q.eq("especie", especie)
    filas = q.order("creado_en", desc=True).limit(300).execute().data
    if lat is not None and lng is not None:
        for f in filas:
            f["distancia_km"] = (
                round(_distancia_km(lat, lng, f["lat"], f["lng"]), 1) if f.get("lat") is not None else None
            )
        filas = [f for f in filas if f["distancia_km"] is not None and f["distancia_km"] <= km]
        filas.sort(key=lambda f: f["distancia_km"])
    response.headers["Cache-Control"] = "public, max-age=60"
    return [_publica(f) for f in _con_fotos(filas[:100])]


@router.get("/publico/perdidas/{perdida_id}", dependencies=[Depends(limitar_publico)])
def ver(perdida_id: UUID, response: Response):
    res = sb_servicio().table("perdidas").select(CAMPOS).eq("id", str(perdida_id)).neq("estado", "oculta").limit(1).execute().data
    if not res:
        raise HTTPException(404, "No encontramos ese aviso")
    response.headers["Cache-Control"] = "public, max-age=30"
    return _publica(_con_fotos(res)[0], con_telefono=res[0]["estado"] == "activa")


# ---------- avisos del autor ----------


class DatosAviso(BaseModel):
    tipo: Literal["perdida", "encontrada"]
    mascota_id: UUID | None = None
    especie: Especie
    nombre: str | None = Field(default=None, max_length=60)
    sexo: Literal["macho", "hembra", "desconocido"] = "desconocido"
    tamano: Literal["chico", "mediano", "grande"] | None = None
    color: str | None = Field(default=None, max_length=80)
    descripcion: str = Field(min_length=10, max_length=2000)
    zona: str = Field(min_length=3, max_length=120)
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    ocurrido_el: date
    telefono: str | None = Field(default=None, max_length=30)

    @model_validator(mode="after")
    def validar(self):
        self.nombre, self.color = _limpio(self.nombre), _limpio(self.color)
        self.descripcion, self.zona = self.descripcion.strip(), self.zona.strip()
        if len(self.descripcion) < 10:
            raise ValueError("Contá un poco más en la descripción")
        if len(self.zona) < 3:
            raise ValueError("Indicá la zona o el barrio")
        self.telefono = _telefono(self.telefono)
        if (self.lat is None) != (self.lng is None):
            raise ValueError("La ubicación está incompleta")
        self.lat, self.lng = _redondear(self.lat), _redondear(self.lng)
        hoy = datetime.now(ZONA).date()
        if self.ocurrido_el > hoy or self.ocurrido_el < hoy - timedelta(days=DIAS_VISIBLE):
            raise ValueError("Revisá la fecha: no puede ser futura ni de hace más de 4 meses")
        if self.tipo == "encontrada":
            self.mascota_id = None
        return self


def _aviso(pid: str, usuario_id: str | None = None) -> dict:
    q = sb_servicio().table("perdidas").select(CAMPOS).eq("id", pid)
    if usuario_id:
        q = q.eq("usuario_id", usuario_id)
    res = q.limit(1).execute().data
    if not res:
        raise HTTPException(404, "No encontramos ese aviso")
    return res[0]


def _mio(pid: str, usuario_id: str) -> dict:
    f = _con_fotos([_aviso(pid, usuario_id)])[0]
    f.pop("fotos_ruta", None)
    return f


@router.post("/perdidas", status_code=201, dependencies=[Depends(limitar_avisos)])
def publicar(datos: DatosAviso, usuario: dict = Depends(usuario_actual)):
    sb = sb_servicio()
    activos = sb.table("perdidas").select("id", count="exact").eq("usuario_id", usuario["id"]).eq("estado", "activa").execute().count or 0
    if activos >= MAX_ACTIVOS:
        raise HTTPException(409, f"Tenés {MAX_ACTIVOS} avisos activos. Marcá alguno como resuelto antes de publicar otro")
    foto_mascota = None
    if datos.mascota_id:
        mid = str(datos.mascota_id)
        _mi_vinculo(usuario["id"], mid)
        if sb.table("perdidas").select("id").eq("mascota_id", mid).eq("estado", "activa").limit(1).execute().data:
            raise HTTPException(409, "Ya hay un aviso activo para esta mascota")
        foto_mascota = (sb.table("mascotas").select("foto_url").eq("id", mid).limit(1).execute().data or [{}])[0].get("foto_url")
    fila = {**datos.model_dump(mode="json"), "usuario_id": usuario["id"]}
    try:
        nuevo = sb.table("perdidas").insert(fila).execute().data[0]
    except Exception as e:
        if "perdidas_una_activa_por_mascota" in str(e):
            raise HTTPException(409, "Ya hay un aviso activo para esta mascota")
        raise
    if foto_mascota:
        destino = f"perdidas/{nuevo['id']}/{uuid.uuid4()}.{foto_mascota.rsplit('.', 1)[-1]}"
        if copiar(foto_mascota, destino):
            sb.table("perdidas").update({"fotos": [destino]}).eq("id", nuevo["id"]).execute()
    return _mio(nuevo["id"], usuario["id"])


@router.put("/perdidas/{perdida_id}")
def editar(perdida_id: UUID, datos: DatosAviso, usuario: dict = Depends(usuario_actual)):
    pid = str(perdida_id)
    actual = _aviso(pid, usuario["id"])
    if actual["estado"] == "oculta":
        raise HTTPException(409, "Este aviso fue ocultado por moderación")
    cambios = datos.model_dump(mode="json", exclude={"mascota_id", "tipo"})
    sb_servicio().table("perdidas").update(cambios).eq("id", pid).execute()
    return _mio(pid, usuario["id"])


class CambioEstado(BaseModel):
    estado: Literal["activa", "resuelta"]


@router.post("/perdidas/{perdida_id}/estado")
def cambiar_estado(perdida_id: UUID, datos: CambioEstado, usuario: dict = Depends(usuario_actual)):
    pid = str(perdida_id)
    actual = _aviso(pid, usuario["id"])
    if actual["estado"] == "oculta":
        raise HTTPException(409, "Este aviso fue ocultado por moderación")
    cambios: dict = {"estado": datos.estado, "resuelta_en": datetime.now(timezone.utc).isoformat() if datos.estado == "resuelta" else None}
    try:
        sb_servicio().table("perdidas").update(cambios).eq("id", pid).execute()
    except Exception as e:
        if "perdidas_una_activa_por_mascota" in str(e):
            raise HTTPException(409, "Ya hay otro aviso activo para esta mascota")
        raise
    return _mio(pid, usuario["id"])


@router.delete("/perdidas/{perdida_id}")
def borrar_aviso(perdida_id: UUID, usuario: dict = Depends(usuario_actual)):
    pid = str(perdida_id)
    actual = _aviso(pid, usuario["id"])
    sb_servicio().table("perdidas").delete().eq("id", pid).execute()
    borrar(actual.get("fotos") or [])
    return {"ok": True}


@router.get("/mis-perdidas")
def mis_avisos(usuario: dict = Depends(usuario_actual)):
    sb = sb_servicio()
    filas = _con_fotos(sb.table("perdidas").select(CAMPOS).eq("usuario_id", usuario["id"]).order("creado_en", desc=True).limit(50).execute().data)
    ids = [f["id"] for f in filas]
    contactos = (
        sb.table("perdida_contactos").select("id, perdida_id, mensaje, telefono, creado_en, autor:usuarios(nombre, email)")
        .in_("perdida_id", ids).order("creado_en", desc=True).limit(300).execute().data
        if ids else []
    )
    for f in filas:
        f.pop("fotos_ruta", None)
        f["contactos"] = [c for c in contactos if c["perdida_id"] == f["id"]]
    return filas


class PedidoFoto(BaseModel):
    mime: str = Field(max_length=60)
    bytes: int = Field(gt=0)


class Foto(BaseModel):
    ruta: str = Field(max_length=200)


@router.post("/perdidas/{perdida_id}/fotos/subida", dependencies=[Depends(limitar_fotos)])
def pedir_subida(perdida_id: UUID, datos: PedidoFoto, usuario: dict = Depends(usuario_actual)):
    pid = str(perdida_id)
    actual = _aviso(pid, usuario["id"])
    if len(actual.get("fotos") or []) >= MAX_FOTOS:
        raise HTTPException(409, f"Se pueden subir hasta {MAX_FOTOS} fotos")
    if datos.mime not in MIME_FOTO:
        raise HTTPException(400, "Solo fotos JPG, PNG o WebP")
    if datos.bytes > MAX_BYTES:
        raise HTTPException(400, "La foto pesa más de 10 MB")
    ruta = f"perdidas/{pid}/{uuid.uuid4()}.{MIME_FOTO[datos.mime]}"
    return {"ruta": ruta, "url": link_de_subida(ruta)}


@router.post("/perdidas/{perdida_id}/fotos")
def agregar_foto(perdida_id: UUID, datos: Foto, usuario: dict = Depends(usuario_actual)):
    pid = str(perdida_id)
    actual = _aviso(pid, usuario["id"])
    if not re.fullmatch(rf"perdidas/{pid}/[0-9a-f-]{{36}}\.(jpg|png|webp)", datos.ruta):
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
    fotos = list(actual.get("fotos") or [])
    if datos.ruta not in fotos:
        if len(fotos) >= MAX_FOTOS:
            borrar([datos.ruta])
            raise HTTPException(409, f"Se pueden subir hasta {MAX_FOTOS} fotos")
        fotos.append(datos.ruta)
        sb_servicio().table("perdidas").update({"fotos": fotos}).eq("id", pid).execute()
    return _mio(pid, usuario["id"])


@router.delete("/perdidas/{perdida_id}/fotos")
def quitar_foto(perdida_id: UUID, indice: int = Query(ge=0, lt=MAX_FOTOS), usuario: dict = Depends(usuario_actual)):
    pid = str(perdida_id)
    actual = _aviso(pid, usuario["id"])
    fotos = list(actual.get("fotos") or [])
    if indice >= len(fotos):
        raise HTTPException(404, "Esa foto no está en el aviso")
    ruta = fotos.pop(indice)
    sb_servicio().table("perdidas").update({"fotos": fotos}).eq("id", pid).execute()
    borrar([ruta])
    return _mio(pid, usuario["id"])


# ---------- contacto y moderación ----------


class Contacto(BaseModel):
    mensaje: str = Field(min_length=5, max_length=1000)
    telefono: str | None = Field(default=None, max_length=30)

    @model_validator(mode="after")
    def validar(self):
        self.mensaje = self.mensaje.strip()
        if len(self.mensaje) < 5:
            raise ValueError("Escribí un mensaje un poco más largo")
        self.telefono = _telefono(self.telefono)
        return self


@router.post("/perdidas/{perdida_id}/contactar", status_code=201, dependencies=[Depends(limitar_contactos)])
def contactar(perdida_id: UUID, datos: Contacto, usuario: dict = Depends(usuario_actual)):
    pid = str(perdida_id)
    aviso = _aviso(pid)
    if aviso["estado"] != "activa":
        raise HTTPException(409, "Este aviso ya no está activo")
    if aviso["usuario_id"] == usuario["id"]:
        raise HTTPException(409, "Este aviso es tuyo")
    sb = sb_servicio()
    sb.table("perdida_contactos").insert({"perdida_id": pid, "usuario_id": usuario["id"], **datos.model_dump()}).execute()
    yo = (sb.table("usuarios").select("nombre, email").eq("id", usuario["id"]).limit(1).execute().data or [{}])[0]
    quien = yo.get("nombre") or "Una persona"
    contacto = " · ".join(x for x in [yo.get("email"), datos.telefono] if x)
    que = aviso.get("nombre") or ("la mascota que encontraste" if aviso["tipo"] == "encontrada" else "tu mascota")
    avisar_usuario(
        aviso["usuario_id"], "perdida_contacto",
        f"Te escribieron por {que}",
        f"{quien} te escribió por tu aviso en Vete: \"{datos.mensaje}\". Podés responderle a: {contacto}.",
        {"perdida_id": pid, "link": f"{config().frontend_url}/inicio#perdidas"},
    )
    return {"ok": True}


@router.post("/perdidas/{perdida_id}/reportar", dependencies=[Depends(limitar_reportes)])
def reportar(perdida_id: UUID, usuario: dict = Depends(usuario_actual)):
    pid = str(perdida_id)
    aviso = _aviso(pid)
    if aviso["estado"] == "oculta":
        return {"ok": True}
    sb = sb_servicio()
    sb.table("perdidas").update({"reportes": (aviso.get("reportes") or 0) + 1}).eq("id", pid).execute()
    for a in sb.table("usuarios").select("id").eq("rol", "admin").execute().data:
        avisar_usuario(
            a["id"], "perdida_reportada", "Reportaron un aviso de mascota perdida",
            "Alguien reportó un aviso de Perdidas y encontradas. Revisalo y ocultalo si no corresponde.",
            {"perdida_id": pid, "link": f"{config().frontend_url}/perdidas/{pid}"},
        )
    return {"ok": True}


class Moderacion(BaseModel):
    ocultar: bool
    motivo: str | None = Field(default=None, max_length=300)


@router.post("/admin/perdidas/{perdida_id}/moderar")
def moderar(perdida_id: UUID, datos: Moderacion, admin: dict = Depends(solo_admin)):
    pid = str(perdida_id)
    _aviso(pid)
    motivo = _limpio(datos.motivo) if datos.ocultar else None
    cambios = {"estado": "oculta", "oculta_motivo": motivo} if datos.ocultar else {"estado": "activa", "oculta_motivo": None, "reportes": 0}
    try:
        sb_servicio().table("perdidas").update(cambios).eq("id", pid).execute()
    except Exception as e:
        if "perdidas_una_activa_por_mascota" in str(e):
            raise HTTPException(409, "Ya hay otro aviso activo para esa mascota")
        raise
    return {"ok": True}


@router.get("/admin/perdidas/{perdida_id}")
def ver_admin(perdida_id: UUID, admin: dict = Depends(solo_admin)):
    f = _con_fotos([_aviso(str(perdida_id))])[0]
    f.pop("fotos_ruta", None)
    return f


# ---------- chapita QR ----------


class DatosPlaca(BaseModel):
    activa: bool = True
    mensaje: str | None = Field(default=None, max_length=300)
    mostrar_telefono: bool = False
    telefono: str | None = Field(default=None, max_length=30)
    mostrar_salud: bool = True

    @model_validator(mode="after")
    def validar(self):
        self.mensaje = _limpio(self.mensaje)
        self.telefono = _telefono(self.telefono)
        if self.mostrar_telefono and not self.telefono:
            raise ValueError("Para mostrar un teléfono, escribilo")
        return self


def _codigo() -> str:
    return "".join(secrets.choice(LETRAS_CODIGO) for _ in range(8))


def _placa(mid: str) -> dict | None:
    res = sb_servicio().table("placas").select("*").eq("mascota_id", mid).limit(1).execute().data
    return res[0] if res else None


def _vista_placa(mid: str) -> dict:
    placa = _placa(mid)
    hallazgos = (
        sb_servicio().table("placa_hallazgos").select("id, nombre, telefono, mensaje, lat, lng, creado_en")
        .eq("mascota_id", mid).order("creado_en", desc=True).limit(20).execute().data
    )
    return {"placa": placa, "hallazgos": hallazgos}


@router.get("/mis-mascotas/{mascota_id}/placa")
def ver_placa(mascota_id: UUID, usuario: dict = Depends(usuario_actual)):
    mid = str(mascota_id)
    _mi_vinculo(usuario["id"], mid)
    return _vista_placa(mid)


def _exigir_titular(usuario_id: str, mid: str) -> None:
    if _mi_vinculo(usuario_id, mid)["rol"] != "titular":
        raise HTTPException(403, "Solo quien figura como titular puede configurar la chapita")


@router.put("/mis-mascotas/{mascota_id}/placa")
def guardar_placa(mascota_id: UUID, datos: DatosPlaca, usuario: dict = Depends(usuario_actual)):
    mid = str(mascota_id)
    _exigir_titular(usuario["id"], mid)
    sb = sb_servicio()
    if _placa(mid):
        sb.table("placas").update(datos.model_dump()).eq("mascota_id", mid).execute()
    else:
        for _ in range(5):
            try:
                sb.table("placas").insert({"codigo": _codigo(), "mascota_id": mid, **datos.model_dump()}).execute()
                break
            except Exception as e:
                if "placas_pkey" not in str(e):
                    raise
    return _vista_placa(mid)


@router.post("/mis-mascotas/{mascota_id}/placa/nuevo-codigo")
def nuevo_codigo(mascota_id: UUID, usuario: dict = Depends(usuario_actual)):
    mid = str(mascota_id)
    _exigir_titular(usuario["id"], mid)
    if not _placa(mid):
        raise HTTPException(404, "Primero activá la chapita")
    for _ in range(5):
        try:
            sb_servicio().table("placas").update({"codigo": _codigo()}).eq("mascota_id", mid).execute()
            break
        except Exception as e:
            if "placas_pkey" not in str(e):
                raise
    return _vista_placa(mid)


def _placa_publica(codigo: str) -> dict:
    codigo = codigo.upper()
    if not re.fullmatch(r"[A-HJ-NP-Z2-9]{8}", codigo):
        raise HTTPException(404, "No encontramos esa chapita")
    res = sb_servicio().table("placas").select("*").eq("codigo", codigo).eq("activa", True).limit(1).execute().data
    if not res:
        raise HTTPException(404, "Esta chapita no está activa")
    return res[0]


@router.get("/publico/placa/{codigo}", dependencies=[Depends(limitar_publico)])
def ver_placa_publica(codigo: str, response: Response):
    placa = _placa_publica(codigo)
    mid = placa["mascota_id"]
    sb = sb_servicio()
    m = sb.table("mascotas").select("nombre, especie, raza, sexo, color, foto_url, fallecida_en").eq("id", mid).limit(1).execute().data
    if not m or m[0].get("fallecida_en"):
        raise HTTPException(404, "Esta chapita no está activa")
    mascota = con_foto(m)[0]
    mascota.pop("fallecida_en", None)
    salud = []
    if placa["mostrar_salud"]:
        salud = [
            c["descripcion"] for c in
            sb.table("condiciones").select("descripcion").eq("mascota_id", mid).eq("activa", True).in_("tipo", ["alergia", "cronica"]).limit(10).execute().data
        ]
    perdida = sb.table("perdidas").select("id").eq("mascota_id", mid).eq("estado", "activa").limit(1).execute().data
    response.headers["Cache-Control"] = "no-store"
    return {
        "mascota": mascota,
        "mensaje": placa.get("mensaje"),
        "telefono": placa["telefono"] if placa["mostrar_telefono"] else None,
        "salud": salud,
        "perdida_id": perdida[0]["id"] if perdida else None,
    }


class Hallazgo(BaseModel):
    nombre: str | None = Field(default=None, max_length=80)
    telefono: str | None = Field(default=None, max_length=30)
    mensaje: str = Field(min_length=5, max_length=1000)
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)

    @model_validator(mode="after")
    def validar(self):
        self.nombre = _limpio(self.nombre)
        self.mensaje = self.mensaje.strip()
        if len(self.mensaje) < 5:
            raise ValueError("Escribí un mensaje un poco más largo")
        self.telefono = _telefono(self.telefono)
        if (self.lat is None) != (self.lng is None):
            self.lat = self.lng = None
        return self


@router.post("/publico/placa/{codigo}/encontre", status_code=201, dependencies=[Depends(limitar_hallazgos)])
def encontre(codigo: str, datos: Hallazgo):
    placa = _placa_publica(codigo)
    mid = placa["mascota_id"]
    sb = sb_servicio()
    sb.table("placa_hallazgos").insert({"mascota_id": mid, **datos.model_dump()}).execute()
    nombre = (sb.table("mascotas").select("nombre").eq("id", mid).limit(1).execute().data or [{}])[0].get("nombre") or "tu mascota"
    partes = [f"{datos.nombre or 'Alguien'} escaneó la chapita de {nombre} y te dejó este mensaje: \"{datos.mensaje}\"."]
    if datos.telefono:
        partes.append(f"Teléfono para responder: {datos.telefono}.")
    if datos.lat is not None:
        partes.append(f"Compartió su ubicación: https://www.openstreetmap.org/?mlat={datos.lat:.5f}&mlon={datos.lng:.5f}#map=17/{datos.lat:.5f}/{datos.lng:.5f}")
    tutores = (
        sb.table("mascota_tutores").select("usuario_id").eq("mascota_id", mid).eq("estado", "activo")
        .not_.is_("usuario_id", "null").execute().data
    )
    for t in tutores:
        avisar_usuario(
            t["usuario_id"], "placa_hallazgo", f"Encontraron a {nombre}", " ".join(partes),
            {"mascota_id": mid, "link": f"{config().frontend_url}/mascota/{mid}?ver=chapita"},
        )
    return {"ok": True}
