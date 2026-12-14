import re
import uuid
from datetime import datetime, timezone
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field, model_validator

from archivos import MAX_BYTES, borrar, info, link_de_subida, links_firmados
from deps import TODOS_LOS_ROLES, Limitador, exigir_rol, limitar_publico, solo_admin, usuario_actual
from supabase_cliente import sb_servicio

router = APIRouter(tags=["contenidos"])

limitar_fotos = Limitador(30, 3600, "Subiste muchas fotos seguidas. Probá más tarde")
ESCRIBEN = {"titular", "profesional"}
MIME_FOTO = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}
MAX_POR_NEGOCIO = 200
LISTA = "id, prestador_id, tipo, tema, especies, titulo, resumen, foto, estado, oculto_motivo, es_prueba, publicado_en, creado_en"
Tipo = Literal["noticia", "consejo", "programa"]
Tema = Literal["salud", "alimentacion", "comportamiento", "adiestramiento", "cuidados", "adopcion", "otro"]
Especie = Literal["perro", "gato", "ave", "conejo", "roedor", "reptil", "otro"]


def _ahora() -> str:
    return datetime.now(timezone.utc).isoformat()


def _con_fotos(filas: list[dict]) -> list[dict]:
    links = links_firmados([f.get("foto") for f in filas])
    for f in filas:
        f["foto_ruta"] = f.get("foto")
        f["foto"] = links.get(f.get("foto") or "")
    return filas


def _cantidad_lecciones(filas: list[dict]) -> list[dict]:
    ids = [f["id"] for f in filas if f["tipo"] == "programa"]
    cuenta: dict[str, int] = {}
    if ids:
        for l in sb_servicio().table("programa_lecciones").select("contenido_id").in_("contenido_id", ids).execute().data:
            cuenta[l["contenido_id"]] = cuenta.get(l["contenido_id"], 0) + 1
    for f in filas:
        f["lecciones_total"] = cuenta.get(f["id"], 0)
    return filas


def _visible(f: dict) -> bool:
    autor = f.get("autor")
    return f["estado"] == "publicado" and (f.get("prestador_id") is None or (autor or {}).get("estado") == "aprobado")


def _publica(f: dict) -> dict:
    for k in ("foto_ruta", "oculto_motivo", "estado"):
        f.pop(k, None)
    if f.get("autor"):
        f["autor"].pop("estado", None)
    return f


@router.get("/publico/contenidos", dependencies=[Depends(limitar_publico)])
def buscar(
    response: Response,
    tipo: Tipo | None = None,
    tema: Tema | None = None,
    especie: Especie | None = None,
    prestador_id: UUID | None = None,
):
    q = (
        sb_servicio().table("contenidos")
        .select(f"{LISTA}, autor:prestadores(id, nombre, tipo, estado)")
        .eq("estado", "publicado")
    )
    if tipo:
        q = q.eq("tipo", tipo)
    if tema:
        q = q.eq("tema", tema)
    if prestador_id:
        q = q.eq("prestador_id", str(prestador_id))
    filas = [f for f in q.order("publicado_en", desc=True).limit(300).execute().data if _visible(f)]
    if especie:
        filas = [f for f in filas if not f.get("especies") or especie in f["especies"]]
    response.headers["Cache-Control"] = "public, max-age=120"
    return [_publica(f) for f in _cantidad_lecciones(_con_fotos(filas[:120]))]


def _lecciones(cid: str) -> list[dict]:
    return (
        sb_servicio().table("programa_lecciones").select("id, orden, titulo, cuerpo, minutos")
        .eq("contenido_id", cid).order("orden").execute().data
    )


@router.get("/publico/contenidos/{contenido_id}", dependencies=[Depends(limitar_publico)])
def ver(contenido_id: UUID, response: Response):
    res = (
        sb_servicio().table("contenidos")
        .select(f"{LISTA}, cuerpo, autor:prestadores(id, nombre, tipo, estado)")
        .eq("id", str(contenido_id)).limit(1).execute().data
    )
    if not res or not _visible(res[0]):
        raise HTTPException(404, "No encontramos ese contenido")
    f = _con_fotos(res)[0]
    f["lecciones"] = _lecciones(f["id"]) if f["tipo"] == "programa" else []
    response.headers["Cache-Control"] = "public, max-age=120"
    return _publica(f)


def _programa_publicado(cid: str) -> dict:
    res = (
        sb_servicio().table("contenidos").select("id, tipo, estado, prestador_id, autor:prestadores(estado)")
        .eq("id", cid).limit(1).execute().data
    )
    if not res or res[0]["tipo"] != "programa" or not _visible(res[0]):
        raise HTTPException(404, "No encontramos ese programa")
    return res[0]


@router.get("/programas/{contenido_id}/progreso")
def progreso(contenido_id: UUID, usuario: dict = Depends(usuario_actual)):
    filas = (
        sb_servicio().table("programa_progreso").select("leccion_id, hecha_en")
        .eq("usuario_id", usuario["id"]).eq("contenido_id", str(contenido_id)).execute().data
    )
    return {f["leccion_id"]: f["hecha_en"] for f in filas}


@router.post("/programas/{contenido_id}/lecciones/{leccion_id}/hecha")
def marcar(contenido_id: UUID, leccion_id: UUID, usuario: dict = Depends(usuario_actual)):
    cid, lid = str(contenido_id), str(leccion_id)
    _programa_publicado(cid)
    sb = sb_servicio()
    if not sb.table("programa_lecciones").select("id").eq("id", lid).eq("contenido_id", cid).limit(1).execute().data:
        raise HTTPException(404, "No encontramos esa lección")
    sb.table("programa_progreso").upsert(
        {"usuario_id": usuario["id"], "leccion_id": lid, "contenido_id": cid},
        on_conflict="usuario_id,leccion_id",
    ).execute()
    return progreso(contenido_id, usuario)


@router.delete("/programas/{contenido_id}/lecciones/{leccion_id}/hecha")
def desmarcar(contenido_id: UUID, leccion_id: UUID, usuario: dict = Depends(usuario_actual)):
    sb_servicio().table("programa_progreso").delete().eq("usuario_id", usuario["id"]).eq("leccion_id", str(leccion_id)).execute()
    return progreso(contenido_id, usuario)


@router.get("/mis-programas")
def mis_programas(usuario: dict = Depends(usuario_actual)):
    sb = sb_servicio()
    hechas: dict[str, int] = {}
    for f in sb.table("programa_progreso").select("contenido_id").eq("usuario_id", usuario["id"]).execute().data:
        hechas[f["contenido_id"]] = hechas.get(f["contenido_id"], 0) + 1
    if not hechas:
        return []
    filas = (
        sb.table("contenidos").select("id, titulo, tipo, estado, prestador_id, autor:prestadores(nombre, estado)")
        .in_("id", list(hechas)).execute().data
    )
    filas = _cantidad_lecciones([f for f in filas if _visible(f)])
    return [
        {"id": f["id"], "titulo": f["titulo"], "autor": (f.get("autor") or {}).get("nombre"), "hechas": hechas[f["id"]], "total": f["lecciones_total"]}
        for f in filas
    ]


class Leccion(BaseModel):
    id: UUID | None = None
    titulo: str = Field(min_length=2, max_length=120)
    cuerpo: str | None = Field(default=None, max_length=5000)
    minutos: int | None = Field(default=None, ge=1, le=240)


class Contenido(BaseModel):
    tipo: Tipo
    tema: Tema = "cuidados"
    especies: list[Especie] = Field(default_factory=list, max_length=7)
    titulo: str = Field(min_length=3, max_length=120)
    resumen: str | None = Field(default=None, max_length=300)
    cuerpo: str | None = Field(default=None, max_length=20000)
    estado: Literal["borrador", "publicado"] = "borrador"
    lecciones: list[Leccion] = Field(default_factory=list, max_length=60)

    @model_validator(mode="after")
    def limpiar(self):
        self.titulo = self.titulo.strip()
        self.resumen = (self.resumen or "").strip() or None
        self.cuerpo = (self.cuerpo or "").strip() or None
        self.especies = sorted(set(self.especies))
        if self.tipo != "programa":
            self.lecciones = []
        if self.estado == "publicado":
            if self.tipo == "programa" and not self.lecciones:
                raise ValueError("Un programa necesita al menos una lección para publicarse")
            if self.tipo != "programa" and not self.cuerpo:
                raise ValueError("Falta el texto para publicarlo")
        return self


def _contenido(cid: str, pid: str | None) -> dict:
    q = sb_servicio().table("contenidos").select(f"{LISTA}, cuerpo").eq("id", cid)
    q = q.eq("prestador_id", pid) if pid else q.is_("prestador_id", "null")
    res = q.limit(1).execute().data
    if not res:
        raise HTTPException(404, "No encontramos ese contenido")
    return res[0]


def _completo(cid: str, pid: str | None) -> dict:
    f = _con_fotos([_contenido(cid, pid)])[0]
    f["lecciones"] = _lecciones(cid) if f["tipo"] == "programa" else []
    return f


def _sincronizar_lecciones(cid: str, lecciones: list[Leccion]) -> None:
    sb = sb_servicio()
    existentes = {l["id"] for l in sb.table("programa_lecciones").select("id").eq("contenido_id", cid).execute().data}
    quedan = {str(l.id) for l in lecciones if l.id and str(l.id) in existentes}
    sobran = list(existentes - quedan)
    if sobran:
        sb.table("programa_lecciones").delete().in_("id", sobran).execute()
    for i, l in enumerate(lecciones, start=1):
        fila = {"orden": i, "titulo": l.titulo.strip(), "cuerpo": (l.cuerpo or "").strip() or None, "minutos": l.minutos}
        if l.id and str(l.id) in existentes:
            sb.table("programa_lecciones").update(fila).eq("id", str(l.id)).execute()
        else:
            sb.table("programa_lecciones").insert({**fila, "contenido_id": cid}).execute()


def _guardar(datos: Contenido, usuario: dict, pid: str | None, cid: str | None) -> dict:
    sb = sb_servicio()
    fila = datos.model_dump(exclude={"lecciones"})
    if cid:
        actual = _contenido(cid, pid)
        if actual["estado"] == "oculto":
            raise HTTPException(409, f"Lo ocultó la moderación de Vete: {actual.get('oculto_motivo') or 'sin motivo'}")
        if datos.estado == "publicado" and not actual.get("publicado_en"):
            fila["publicado_en"] = _ahora()
        sb.table("contenidos").update(fila).eq("id", cid).execute()
    else:
        if pid:
            hay = sb.table("contenidos").select("id", count="exact").eq("prestador_id", pid).execute().count or 0
            if hay >= MAX_POR_NEGOCIO:
                raise HTTPException(409, f"Llegaste a {MAX_POR_NEGOCIO} contenidos. Borrá alguno viejo")
        cid = sb.table("contenidos").insert({
            **fila, "prestador_id": pid, "autor_id": usuario["id"],
            "publicado_en": _ahora() if datos.estado == "publicado" else None,
        }).execute().data[0]["id"]
    if datos.tipo == "programa":
        _sincronizar_lecciones(cid, datos.lecciones)
    return _completo(cid, pid)


def _borrar(cid: str, pid: str | None) -> dict:
    c = _contenido(cid, pid)
    sb_servicio().table("contenidos").delete().eq("id", cid).execute()
    borrar([c.get("foto")])
    return {"ok": True}


class PedidoFoto(BaseModel):
    mime: str = Field(max_length=60)
    bytes: int = Field(gt=0)


class Foto(BaseModel):
    ruta: str = Field(max_length=200)


def _pedir_subida(cid: str, pid: str | None, datos: PedidoFoto) -> dict:
    _contenido(cid, pid)
    if datos.mime not in MIME_FOTO:
        raise HTTPException(400, "Solo fotos JPG, PNG o WebP")
    if datos.bytes > MAX_BYTES:
        raise HTTPException(400, "La foto pesa más de 10 MB")
    ruta = f"contenidos/{cid}/{uuid.uuid4()}.{MIME_FOTO[datos.mime]}"
    return {"ruta": ruta, "url": link_de_subida(ruta)}


def _poner_foto(cid: str, pid: str | None, datos: Foto) -> dict:
    c = _contenido(cid, pid)
    if not re.fullmatch(rf"contenidos/{cid}/[0-9a-f-]{{36}}\.(jpg|png|webp)", datos.ruta):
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
    sb_servicio().table("contenidos").update({"foto": datos.ruta}).eq("id", cid).execute()
    if c.get("foto") and c["foto"] != datos.ruta:
        borrar([c["foto"]])
    return _completo(cid, pid)


@router.get("/prestadores/{prestador_id}/contenidos")
def del_negocio(prestador_id: UUID, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, TODOS_LOS_ROLES)
    filas = sb_servicio().table("contenidos").select(LISTA).eq("prestador_id", pid).order("creado_en", desc=True).limit(MAX_POR_NEGOCIO).execute().data
    return _cantidad_lecciones(_con_fotos(filas))


@router.get("/prestadores/{prestador_id}/contenidos/{contenido_id}")
def uno_del_negocio(prestador_id: UUID, contenido_id: UUID, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, TODOS_LOS_ROLES)
    return _completo(str(contenido_id), pid)


@router.post("/prestadores/{prestador_id}/contenidos", status_code=201)
def crear(prestador_id: UUID, datos: Contenido, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, ESCRIBEN)
    return _guardar(datos, usuario, pid, None)


@router.put("/prestadores/{prestador_id}/contenidos/{contenido_id}")
def editar(prestador_id: UUID, contenido_id: UUID, datos: Contenido, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, ESCRIBEN)
    return _guardar(datos, usuario, pid, str(contenido_id))


@router.delete("/prestadores/{prestador_id}/contenidos/{contenido_id}")
def borrar_del_negocio(prestador_id: UUID, contenido_id: UUID, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, {"titular"})
    return _borrar(str(contenido_id), pid)


@router.post("/prestadores/{prestador_id}/contenidos/{contenido_id}/foto/subida", dependencies=[Depends(limitar_fotos)])
def subida_negocio(prestador_id: UUID, contenido_id: UUID, datos: PedidoFoto, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, ESCRIBEN)
    return _pedir_subida(str(contenido_id), pid, datos)


@router.post("/prestadores/{prestador_id}/contenidos/{contenido_id}/foto")
def foto_negocio(prestador_id: UUID, contenido_id: UUID, datos: Foto, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, ESCRIBEN)
    return _poner_foto(str(contenido_id), pid, datos)


@router.get("/admin/contenidos")
def admin_lista(vista: Literal["vete", "negocios"] = "vete", admin: dict = Depends(solo_admin)):
    q = sb_servicio().table("contenidos").select(f"{LISTA}, autor:prestadores(id, nombre, tipo)")
    q = q.is_("prestador_id", "null") if vista == "vete" else q.not_.is_("prestador_id", "null")
    return _cantidad_lecciones(_con_fotos(q.order("creado_en", desc=True).limit(300).execute().data))


@router.get("/admin/contenidos/{contenido_id}")
def admin_uno(contenido_id: UUID, admin: dict = Depends(solo_admin)):
    return _completo(str(contenido_id), None)


@router.post("/admin/contenidos", status_code=201)
def admin_crear(datos: Contenido, admin: dict = Depends(solo_admin)):
    return _guardar(datos, admin, None, None)


@router.put("/admin/contenidos/{contenido_id}")
def admin_editar(contenido_id: UUID, datos: Contenido, admin: dict = Depends(solo_admin)):
    return _guardar(datos, admin, None, str(contenido_id))


@router.delete("/admin/contenidos/{contenido_id}")
def admin_borrar(contenido_id: UUID, admin: dict = Depends(solo_admin)):
    return _borrar(str(contenido_id), None)


@router.post("/admin/contenidos/{contenido_id}/foto/subida", dependencies=[Depends(limitar_fotos)])
def admin_subida(contenido_id: UUID, datos: PedidoFoto, admin: dict = Depends(solo_admin)):
    return _pedir_subida(str(contenido_id), None, datos)


@router.post("/admin/contenidos/{contenido_id}/foto")
def admin_foto(contenido_id: UUID, datos: Foto, admin: dict = Depends(solo_admin)):
    return _poner_foto(str(contenido_id), None, datos)


class Moderacion(BaseModel):
    estado: Literal["oculto", "publicado"]
    motivo: str | None = Field(default=None, max_length=300)


@router.post("/admin/contenidos/{contenido_id}/moderar")
def moderar(contenido_id: UUID, datos: Moderacion, admin: dict = Depends(solo_admin)):
    cid = str(contenido_id)
    res = sb_servicio().table("contenidos").select("id, estado, publicado_en").eq("id", cid).limit(1).execute().data
    if not res:
        raise HTTPException(404, "No encontramos ese contenido")
    motivo = (datos.motivo or "").strip() or None
    cambios = {"estado": datos.estado, "oculto_motivo": motivo if datos.estado == "oculto" else None}
    if datos.estado == "publicado" and not res[0].get("publicado_en"):
        cambios["publicado_en"] = _ahora()
    sb_servicio().table("contenidos").update(cambios).eq("id", cid).execute()
    return {"ok": True}
