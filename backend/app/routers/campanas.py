import re
import uuid
from datetime import date, datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field, model_validator

from archivos import MAX_BYTES, borrar, info, link_de_subida, links_firmados
from avisos import ZONA, avisar_miembros, avisar_usuario
from config import config
from deps import TODOS_LOS_ROLES, Limitador, exigir_rol, limitar_publico, rol_en_prestador, usuario_actual
from supabase_cliente import sb_servicio

router = APIRouter(tags=["campañas"])

limitar_aportes = Limitador(10, 3600, "Avisaste muchos aportes seguidos. Probá más tarde")
limitar_fotos = Limitador(30, 3600, "Subiste muchas fotos seguidas. Probá más tarde")
GESTIONAN = {"titular", "recepcion"}
MIME_FOTO = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}
MAX_ACTIVAS = 30
CAMPOS = (
    "id, prestador_id, titulo, tipo, descripcion, necesita, meta_monto, recaudado_extra, alias_pago, titular_cuenta, "
    "link_pago, lugar, desde, hasta, foto, estado, creado_en"
)
TipoCampana = Literal["dinero", "insumos", "voluntariado", "castracion", "vacunacion", "otro"]
ALIAS = re.compile(r"^([A-Za-z0-9.\-]{6,20}|[0-9]{22})$")


def _hoy() -> date:
    return datetime.now(ZONA).date()


def _plata(n) -> str:
    return "$" + f"{round(float(n)):,}".replace(",", ".")


def _con_extras(filas: list[dict]) -> list[dict]:
    if not filas:
        return filas
    links = links_firmados([f.get("foto") for f in filas])
    ids = [f["id"] for f in filas]
    recibidos: dict[str, float] = {}
    aportes: dict[str, int] = {}
    for a in (
        sb_servicio().table("campana_aportes").select("campana_id, monto, estado")
        .in_("campana_id", ids).neq("estado", "no_recibido").execute().data
    ):
        aportes[a["campana_id"]] = aportes.get(a["campana_id"], 0) + 1
        if a["estado"] == "recibido" and a.get("monto") is not None:
            recibidos[a["campana_id"]] = recibidos.get(a["campana_id"], 0) + float(a["monto"])
    for f in filas:
        f["foto_ruta"] = f.get("foto")
        f["foto"] = links.get(f.get("foto") or "")
        f["recaudado"] = round(float(f.get("recaudado_extra") or 0) + recibidos.get(f["id"], 0), 2)
        f["aportes"] = aportes.get(f["id"], 0)
    return filas


def _vigente(f: dict) -> bool:
    return f["estado"] == "activa" and (not f.get("hasta") or date.fromisoformat(str(f["hasta"])[:10]) >= _hoy())


def _publica(f: dict) -> dict:
    f.pop("foto_ruta", None)
    f.pop("recaudado_extra", None)
    return f


@router.get("/publico/campanas", dependencies=[Depends(limitar_publico)])
def buscar(response: Response, tipo: TipoCampana | None = None, prestador_id: UUID | None = None):
    q = (
        sb_servicio().table("campanas")
        .select(f"{CAMPOS}, organiza:prestadores(id, nombre, tipo, localidad, estado, es_prueba)")
        .eq("estado", "activa")
    )
    if tipo:
        q = q.eq("tipo", tipo)
    if prestador_id:
        q = q.eq("prestador_id", str(prestador_id))
    filas = [
        f for f in q.order("desde", desc=True).limit(200).execute().data
        if (f.get("organiza") or {}).get("estado") == "aprobado" and _vigente(f)
    ]
    response.headers["Cache-Control"] = "public, max-age=60"
    return [_publica(f) for f in _con_extras(filas)]


def _campana(cid: str, pid: str | None = None) -> dict:
    q = (
        sb_servicio().table("campanas")
        .select(f"{CAMPOS}, organiza:prestadores(id, nombre, tipo, direccion, localidad, telefono, estado, es_prueba)")
        .eq("id", cid)
    )
    if pid:
        q = q.eq("prestador_id", pid)
    res = q.limit(1).execute().data
    if not res:
        raise HTTPException(404, "No encontramos esa campaña")
    return res[0]


@router.get("/publico/campanas/{campana_id}", dependencies=[Depends(limitar_publico)])
def ver(campana_id: UUID, response: Response):
    c = _campana(str(campana_id))
    if c["estado"] == "pausada" or (c.get("organiza") or {}).get("estado") != "aprobado":
        raise HTTPException(404, "No encontramos esa campaña")
    c["vigente"] = _vigente(c)
    response.headers["Cache-Control"] = "public, max-age=60"
    return _publica(_con_extras([c])[0])


class Aporte(BaseModel):
    tipo: Literal["dinero", "insumos", "voluntariado"]
    monto: float | None = Field(default=None, gt=0, le=100_000_000)
    detalle: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def limpiar(self):
        self.detalle = (self.detalle or "").strip() or None
        if self.tipo == "dinero" and not self.monto:
            raise ValueError("Indicá cuánto transferiste")
        if self.tipo != "dinero":
            self.monto = None
        if self.tipo != "dinero" and not self.detalle:
            raise ValueError("Contá qué vas a llevar o cuándo podés ayudar")
        return self


TEXTO_APORTE = {
    "dinero": "avisó que transfirió {monto}",
    "insumos": "avisó que va a llevar: {detalle}",
    "voluntariado": "se ofreció como voluntario/a: {detalle}",
}


@router.post("/campanas/{campana_id}/aportes", status_code=201, dependencies=[Depends(limitar_aportes)])
def avisar_aporte(campana_id: UUID, datos: Aporte, usuario: dict = Depends(usuario_actual)):
    c = _campana(str(campana_id))
    if not _vigente(c) or (c.get("organiza") or {}).get("estado") != "aprobado":
        raise HTTPException(409, "Esta campaña ya no está activa")
    if datos.tipo == "dinero" and not (c.get("alias_pago") or c.get("link_pago")):
        raise HTTPException(409, "Esta campaña no recibe dinero")
    if rol_en_prestador(usuario["id"], c["prestador_id"]):
        raise HTTPException(409, "Sos parte de quien organiza: cargalo como ingreso desde el panel")
    fila = sb_servicio().table("campana_aportes").insert({
        "campana_id": c["id"], "usuario_id": usuario["id"], "tipo": datos.tipo,
        "monto": datos.monto, "detalle": datos.detalle,
    }).execute().data[0]
    quien = usuario.get("nombre") or usuario.get("email") or "Alguien"
    texto = TEXTO_APORTE[datos.tipo].format(monto=_plata(datos.monto or 0), detalle=datos.detalle or "")
    avisar_miembros(
        c["prestador_id"], ["titular", "recepcion"], "campana_aporte",
        f"Nuevo aporte para \"{c['titulo']}\"",
        f"{quien} {texto}.",
        {"campana_id": c["id"], "link": f"{config().frontend_url}/negocio/{c['prestador_id']}?ver=campanas"},
    )
    return fila


@router.get("/mis-aportes")
def mis_aportes(usuario: dict = Depends(usuario_actual)):
    return (
        sb_servicio().table("campana_aportes")
        .select("id, tipo, monto, detalle, estado, creado_en, campana:campanas(id, titulo, organiza:prestadores(id, nombre))")
        .eq("usuario_id", usuario["id"]).order("creado_en", desc=True).limit(50).execute().data
    )


@router.get("/prestadores/{prestador_id}/campanas")
def del_negocio(prestador_id: UUID, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, TODOS_LOS_ROLES)
    filas = (
        sb_servicio().table("campanas").select(CAMPOS).eq("prestador_id", pid)
        .order("estado").order("desde", desc=True).limit(100).execute().data
    )
    filas = _con_extras(filas)
    ids = [f["id"] for f in filas]
    nuevos: dict[str, int] = {}
    if ids:
        for a in sb_servicio().table("campana_aportes").select("campana_id").in_("campana_id", ids).eq("estado", "avisado").execute().data:
            nuevos[a["campana_id"]] = nuevos.get(a["campana_id"], 0) + 1
    for f in filas:
        f["vigente"] = _vigente(f)
        f["por_confirmar"] = nuevos.get(f["id"], 0)
    return filas


class Campana(BaseModel):
    titulo: str = Field(min_length=3, max_length=90)
    tipo: TipoCampana
    descripcion: str | None = Field(default=None, max_length=3000)
    necesita: str | None = Field(default=None, max_length=1000)
    meta_monto: float | None = Field(default=None, gt=0, le=1_000_000_000)
    recaudado_extra: float = Field(default=0, ge=0, le=1_000_000_000)
    alias_pago: str | None = Field(default=None, max_length=22)
    titular_cuenta: str | None = Field(default=None, max_length=80)
    link_pago: str | None = Field(default=None, max_length=300)
    lugar: str | None = Field(default=None, max_length=200)
    desde: date | None = None
    hasta: date | None = None
    estado: Literal["activa", "pausada", "terminada"] = "activa"

    @model_validator(mode="after")
    def limpiar(self):
        self.titulo = self.titulo.strip()
        for campo in ("descripcion", "necesita", "alias_pago", "titular_cuenta", "link_pago", "lugar"):
            setattr(self, campo, (getattr(self, campo) or "").strip() or None)
        if self.alias_pago and not ALIAS.match(self.alias_pago):
            raise ValueError("El alias tiene que tener de 6 a 20 letras, números, puntos o guiones, o ser un CBU/CVU de 22 números")
        if self.link_pago and not self.link_pago.startswith("https://"):
            raise ValueError("El link de pago tiene que empezar con https://")
        if self.alias_pago and not self.titular_cuenta:
            raise ValueError("Indicá a nombre de quién está la cuenta")
        if self.desde and self.hasta and self.hasta < self.desde:
            raise ValueError("La fecha de fin es anterior a la de inicio")
        return self


def _datos(d: Campana) -> dict:
    fila = d.model_dump()
    fila["desde"] = (d.desde or _hoy()).isoformat()
    fila["hasta"] = d.hasta.isoformat() if d.hasta else None
    return fila


def _una(pid: str, cid: str) -> dict:
    c = _con_extras([_campana(cid, pid)])[0]
    c.pop("organiza", None)
    c["vigente"] = _vigente(c)
    return c


@router.post("/prestadores/{prestador_id}/campanas", status_code=201)
def crear(prestador_id: UUID, datos: Campana, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, GESTIONAN)
    sb = sb_servicio()
    hay = sb.table("campanas").select("id", count="exact").eq("prestador_id", pid).eq("estado", "activa").execute().count or 0
    if hay >= MAX_ACTIVAS:
        raise HTTPException(409, f"Hay {MAX_ACTIVAS} campañas activas. Terminá alguna")
    fila = sb.table("campanas").insert({**_datos(datos), "prestador_id": pid, "creado_por": usuario["id"]}).execute().data[0]
    return _una(pid, fila["id"])


@router.put("/prestadores/{prestador_id}/campanas/{campana_id}")
def editar(prestador_id: UUID, campana_id: UUID, datos: Campana, usuario: dict = Depends(usuario_actual)):
    pid, cid = str(prestador_id), str(campana_id)
    exigir_rol(usuario, pid, GESTIONAN)
    _campana(cid, pid)
    sb_servicio().table("campanas").update(_datos(datos)).eq("id", cid).execute()
    return _una(pid, cid)


@router.delete("/prestadores/{prestador_id}/campanas/{campana_id}")
def borrar_campana(prestador_id: UUID, campana_id: UUID, usuario: dict = Depends(usuario_actual)):
    pid, cid = str(prestador_id), str(campana_id)
    exigir_rol(usuario, pid, {"titular"})
    c = _campana(cid, pid)
    hay = sb_servicio().table("campana_aportes").select("id", count="exact").eq("campana_id", cid).execute().count or 0
    if hay:
        raise HTTPException(409, "Ya tiene aportes registrados: marcala como terminada en vez de borrarla")
    sb_servicio().table("campanas").delete().eq("id", cid).execute()
    borrar([c.get("foto")])
    return {"ok": True}


class PedidoFoto(BaseModel):
    mime: str = Field(max_length=60)
    bytes: int = Field(gt=0)


@router.post("/prestadores/{prestador_id}/campanas/{campana_id}/foto/subida", dependencies=[Depends(limitar_fotos)])
def pedir_subida(prestador_id: UUID, campana_id: UUID, datos: PedidoFoto, usuario: dict = Depends(usuario_actual)):
    pid, cid = str(prestador_id), str(campana_id)
    exigir_rol(usuario, pid, GESTIONAN)
    _campana(cid, pid)
    if datos.mime not in MIME_FOTO:
        raise HTTPException(400, "Solo fotos JPG, PNG o WebP")
    if datos.bytes > MAX_BYTES:
        raise HTTPException(400, "La foto pesa más de 10 MB")
    ruta = f"campanas/{cid}/{uuid.uuid4()}.{MIME_FOTO[datos.mime]}"
    return {"ruta": ruta, "url": link_de_subida(ruta)}


class Foto(BaseModel):
    ruta: str = Field(max_length=200)


@router.post("/prestadores/{prestador_id}/campanas/{campana_id}/foto")
def poner_foto(prestador_id: UUID, campana_id: UUID, datos: Foto, usuario: dict = Depends(usuario_actual)):
    pid, cid = str(prestador_id), str(campana_id)
    exigir_rol(usuario, pid, GESTIONAN)
    c = _campana(cid, pid)
    if not re.fullmatch(rf"campanas/{cid}/[0-9a-f-]{{36}}\.(jpg|png|webp)", datos.ruta):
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
    sb_servicio().table("campanas").update({"foto": datos.ruta}).eq("id", cid).execute()
    if c.get("foto") and c["foto"] != datos.ruta:
        borrar([c["foto"]])
    return _una(pid, cid)


@router.get("/prestadores/{prestador_id}/campanas/{campana_id}/aportes")
def aportes(prestador_id: UUID, campana_id: UUID, usuario: dict = Depends(usuario_actual)):
    pid, cid = str(prestador_id), str(campana_id)
    exigir_rol(usuario, pid, TODOS_LOS_ROLES)
    _campana(cid, pid)
    return (
        sb_servicio().table("campana_aportes")
        .select("id, tipo, monto, detalle, estado, creado_en, persona:usuarios(nombre, email, telefono)")
        .eq("campana_id", cid).order("creado_en", desc=True).limit(300).execute().data
    )


class Confirmacion(BaseModel):
    estado: Literal["recibido", "no_recibido"]


@router.post("/prestadores/{prestador_id}/campanas/{campana_id}/aportes/{aporte_id}")
def confirmar(prestador_id: UUID, campana_id: UUID, aporte_id: UUID, datos: Confirmacion, usuario: dict = Depends(usuario_actual)):
    pid, cid = str(prestador_id), str(campana_id)
    exigir_rol(usuario, pid, GESTIONAN)
    c = _campana(cid, pid)
    res = (
        sb_servicio().table("campana_aportes").update({"estado": datos.estado})
        .eq("id", str(aporte_id)).eq("campana_id", cid).eq("estado", "avisado").execute().data
    )
    if not res:
        raise HTTPException(409, "Ese aporte ya fue revisado. Recargá la lista")
    if datos.estado == "recibido":
        organiza = (c.get("organiza") or {}).get("nombre", "El refugio")
        avisar_usuario(
            res[0]["usuario_id"], "campana_gracias",
            f"¡Gracias por ayudar a {organiza}!",
            f"{organiza} confirmó que recibió tu aporte para \"{c['titulo']}\".",
            {"campana_id": cid, "link": f"{config().frontend_url}/campanas/{cid}"},
        )
    return res[0]
