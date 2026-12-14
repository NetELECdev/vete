import re
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field, model_validator

from avisos import avisar_usuario
from config import config
from deps import Limitador, limitar_publico, solo_admin, usuario_actual
from routers.perdidas import _distancia_km
from routers.resenas import _nombre_corto
from supabase_cliente import sb_servicio

router = APIRouter(tags=["lugares"])

limitar_propuestas = Limitador(10, 86400, "Propusiste muchos lugares hoy. Probá mañana")
limitar_opiniones = Limitador(30, 3600, "Muchas opiniones seguidas. Probá más tarde")

Categoria = Literal["gastronomia", "alojamiento", "plaza_parque", "playa_rio", "comercio", "transporte", "otro"]
EspecieLugar = Literal["perro", "gato", "otro"]
CAMPOS = (
    "id, nombre, categoria, descripcion, condiciones, especies, direccion, localidad, provincia, lat, lng, "
    "web, instagram, telefono, estado, motivo, es_prueba, creado_en, actualizado_en"
)
TELEFONO = r"^\+?[0-9 ()-]{6,20}$"


def _limpio(v: str | None) -> str | None:
    return (v or "").strip() or None


def _con_opiniones(filas: list[dict]) -> list[dict]:
    ids = [f["id"] for f in filas]
    ops = (
        sb_servicio().table("lugar_opiniones").select("lugar_id, sigue, actualizado_en").in_("lugar_id", ids).limit(5000).execute().data
        if ids else []
    )
    for f in filas:
        mias = [o for o in ops if o["lugar_id"] == f["id"]]
        f["confirman"] = sum(1 for o in mias if o["sigue"])
        f["niegan"] = sum(1 for o in mias if not o["sigue"])
        f["ultima_opinion"] = max((o["actualizado_en"] for o in mias), default=None)
    return filas


def _publico(f: dict) -> dict:
    f.pop("motivo", None)
    f.pop("estado", None)
    return f


@router.get("/publico/lugares", dependencies=[Depends(limitar_publico)])
def buscar(
    response: Response,
    categoria: Categoria | None = None,
    especie: EspecieLugar | None = None,
    q: str | None = Query(default=None, max_length=60),
    lat: float | None = Query(default=None, ge=-90, le=90),
    lng: float | None = Query(default=None, ge=-180, le=180),
    km: int = Query(default=25, ge=1, le=500),
):
    consulta = sb_servicio().table("lugares").select(CAMPOS).eq("estado", "aprobado")
    if categoria:
        consulta = consulta.eq("categoria", categoria)
    if especie:
        consulta = consulta.contains("especies", [especie])
    filas = consulta.order("nombre").limit(500).execute().data
    if q and q.strip():
        t = q.strip().lower()
        filas = [f for f in filas if t in f"{f['nombre']} {f['localidad']} {f.get('provincia') or ''}".lower()]
    if lat is not None and lng is not None:
        for f in filas:
            f["distancia_km"] = round(_distancia_km(lat, lng, f["lat"], f["lng"]), 1) if f.get("lat") is not None else None
        filas = [f for f in filas if f["distancia_km"] is not None and f["distancia_km"] <= km]
        filas.sort(key=lambda f: f["distancia_km"])
    response.headers["Cache-Control"] = "public, max-age=120"
    return [_publico(f) for f in _con_opiniones(filas[:200])]


@router.get("/publico/lugares/{lugar_id}", dependencies=[Depends(limitar_publico)])
def ver(lugar_id: UUID, response: Response):
    res = sb_servicio().table("lugares").select(CAMPOS).eq("id", str(lugar_id)).eq("estado", "aprobado").limit(1).execute().data
    if not res:
        raise HTTPException(404, "No encontramos ese lugar")
    lugar = _con_opiniones(res)[0]
    ops = (
        sb_servicio().table("lugar_opiniones").select("sigue, comentario, actualizado_en, autor:usuarios(nombre)")
        .eq("lugar_id", str(lugar_id)).order("actualizado_en", desc=True).limit(20).execute().data
    )
    lugar["opiniones"] = [
        {"sigue": o["sigue"], "comentario": o["comentario"], "fecha": o["actualizado_en"], "autor": _nombre_corto((o.get("autor") or {}).get("nombre"))}
        for o in ops
    ]
    response.headers["Cache-Control"] = "public, max-age=60"
    return _publico(lugar)


class DatosLugar(BaseModel):
    nombre: str = Field(min_length=2, max_length=80)
    categoria: Categoria
    descripcion: str | None = Field(default=None, max_length=1000)
    condiciones: str | None = Field(default=None, max_length=300)
    especies: list[EspecieLugar] = Field(min_length=1, max_length=3)
    direccion: str | None = Field(default=None, max_length=150)
    localidad: str = Field(min_length=2, max_length=80)
    provincia: str | None = Field(default=None, max_length=80)
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    web: str | None = Field(default=None, max_length=200)
    instagram: str | None = Field(default=None, max_length=40)
    telefono: str | None = Field(default=None, max_length=30)

    @model_validator(mode="after")
    def validar(self):
        self.nombre, self.localidad = self.nombre.strip(), self.localidad.strip()
        if len(self.nombre) < 2 or len(self.localidad) < 2:
            raise ValueError("Completá el nombre y la localidad")
        for c in ("descripcion", "condiciones", "direccion", "provincia", "web", "telefono"):
            setattr(self, c, _limpio(getattr(self, c)))
        self.especies = sorted(set(self.especies))
        if self.web:
            if not self.web.startswith("https://"):
                self.web = "https://" + self.web.removeprefix("http://")
            if not re.fullmatch(r"https://\S{3,200}", self.web):
                raise ValueError("La web no parece válida")
        self.instagram = (_limpio(self.instagram) or "").lstrip("@").replace("https://www.instagram.com/", "").strip("/") or None
        if self.instagram and not re.fullmatch(r"[A-Za-z0-9._]{1,30}", self.instagram):
            raise ValueError("El usuario de Instagram no parece válido")
        if self.telefono and not re.fullmatch(TELEFONO, self.telefono):
            raise ValueError("El teléfono no parece válido")
        if (self.lat is None) != (self.lng is None):
            raise ValueError("La ubicación está incompleta")
        if self.lat is not None:
            self.lat, self.lng = round(self.lat, 6), round(self.lng, 6)
        return self


@router.post("/lugares", status_code=201, dependencies=[Depends(limitar_propuestas)])
def proponer(datos: DatosLugar, usuario: dict = Depends(usuario_actual)):
    sb = sb_servicio()
    es_admin = usuario.get("rol") == "admin"
    fila = sb.table("lugares").insert({
        **datos.model_dump(), "propuesto_por": usuario["id"], "estado": "aprobado" if es_admin else "pendiente",
    }).execute().data[0]
    if not es_admin:
        for a in sb.table("usuarios").select("id").eq("rol", "admin").execute().data:
            avisar_usuario(
                a["id"], "lugar_propuesto", "Proponen un lugar pet friendly",
                f"Alguien propuso \"{datos.nombre}\" en {datos.localidad}. Revisalo para que aparezca en Vete.",
                {"lugar_id": fila["id"], "link": f"{config().frontend_url}/admin/lugares"},
            )
    return fila


@router.get("/mis-lugares")
def mis_lugares(usuario: dict = Depends(usuario_actual)):
    return (
        sb_servicio().table("lugares").select("id, nombre, categoria, localidad, estado, motivo, creado_en")
        .eq("propuesto_por", usuario["id"]).order("creado_en", desc=True).limit(50).execute().data
    )


class Opinion(BaseModel):
    sigue: bool
    comentario: str | None = Field(default=None, max_length=300)


@router.get("/lugares/{lugar_id}/mi-opinion")
def mi_opinion(lugar_id: UUID, usuario: dict = Depends(usuario_actual)):
    res = (
        sb_servicio().table("lugar_opiniones").select("sigue, comentario, actualizado_en")
        .eq("lugar_id", str(lugar_id)).eq("usuario_id", usuario["id"]).limit(1).execute().data
    )
    return res[0] if res else None


@router.put("/lugares/{lugar_id}/opinion", dependencies=[Depends(limitar_opiniones)])
def opinar(lugar_id: UUID, datos: Opinion, usuario: dict = Depends(usuario_actual)):
    lid = str(lugar_id)
    sb = sb_servicio()
    if not sb.table("lugares").select("id").eq("id", lid).eq("estado", "aprobado").limit(1).execute().data:
        raise HTTPException(404, "No encontramos ese lugar")
    sb.table("lugar_opiniones").upsert(
        {"lugar_id": lid, "usuario_id": usuario["id"], "sigue": datos.sigue, "comentario": _limpio(datos.comentario)},
        on_conflict="lugar_id,usuario_id",
    ).execute()
    return {"ok": True}


# ---------- administración ----------


@router.get("/admin/lugares")
def admin_lista(estado: Literal["pendiente", "aprobado", "rechazado", "oculto"] = "pendiente", admin: dict = Depends(solo_admin)):
    filas = (
        sb_servicio().table("lugares").select(f"{CAMPOS}, autor:usuarios(nombre, email)")
        .eq("estado", estado).order("creado_en", desc=True).limit(200).execute().data
    )
    return _con_opiniones(filas)


@router.put("/admin/lugares/{lugar_id}")
def admin_editar(lugar_id: UUID, datos: DatosLugar, admin: dict = Depends(solo_admin)):
    res = sb_servicio().table("lugares").update(datos.model_dump()).eq("id", str(lugar_id)).execute().data
    if not res:
        raise HTTPException(404, "No encontramos ese lugar")
    return res[0]


class CambioEstado(BaseModel):
    estado: Literal["aprobado", "rechazado", "oculto"]
    motivo: str | None = Field(default=None, max_length=300)


@router.post("/admin/lugares/{lugar_id}/estado")
def admin_estado(lugar_id: UUID, datos: CambioEstado, admin: dict = Depends(solo_admin)):
    lid = str(lugar_id)
    motivo = _limpio(datos.motivo) if datos.estado != "aprobado" else None
    res = sb_servicio().table("lugares").update({"estado": datos.estado, "motivo": motivo}).eq("id", lid).execute().data
    if not res:
        raise HTTPException(404, "No encontramos ese lugar")
    lugar = res[0]
    if lugar.get("propuesto_por") and lugar["propuesto_por"] != admin["id"] and datos.estado in ("aprobado", "rechazado"):
        if datos.estado == "aprobado":
            asunto, cuerpo, link = (
                f"Ya está publicado {lugar['nombre']}",
                f"Gracias por sumar \"{lugar['nombre']}\" a los lugares pet friendly de Vete.",
                f"{config().frontend_url}/lugares/{lid}",
            )
        else:
            asunto, cuerpo, link = (
                f"No publicamos {lugar['nombre']}",
                f"Revisamos \"{lugar['nombre']}\" y no lo publicamos" + (f": {motivo}." if motivo else "."),
                f"{config().frontend_url}/inicio#lugares",
            )
        avisar_usuario(lugar["propuesto_por"], f"lugar_{datos.estado}", asunto, cuerpo, {"lugar_id": lid, "link": link})
    return lugar
