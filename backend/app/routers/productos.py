from datetime import date
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, model_validator

from deps import usuario_actual
from routers.servicios import _exigir_rol
from supabase_cliente import sb_servicio

router = APIRouter(prefix="/prestadores/{prestador_id}/productos", tags=["productos"])

CATEGORIAS = Literal["alimento", "snacks", "higiene", "farmacia", "accesorios", "juguetes", "camas", "otros"]
ESPECIES = Literal["perro", "gato", "ave", "conejo", "roedor", "reptil", "otro"]
ETAPAS = Literal["cachorro", "adulto", "senior", "todas"]
CAMPOS = (
    "id, nombre, marca, categoria, especie, etapa, presentacion_kg, proteina_pct, grasa_pct, "
    "descripcion, precio, precio_oferta, oferta_hasta, stock, sku, activo"
)
MAXIMO = 1000
EDITAN = {"titular", "recepcion"}


class DatosProducto(BaseModel):
    nombre: str = Field(min_length=2, max_length=120)
    marca: str | None = Field(default=None, max_length=60)
    categoria: CATEGORIAS
    especie: ESPECIES | None = None
    etapa: ETAPAS | None = None
    presentacion_kg: float | None = Field(default=None, gt=0, le=1000)
    proteina_pct: float | None = Field(default=None, ge=0, le=100)
    grasa_pct: float | None = Field(default=None, ge=0, le=100)
    descripcion: str | None = Field(default=None, max_length=500)
    precio: float = Field(ge=0, le=100_000_000)
    precio_oferta: float | None = Field(default=None, ge=0, le=100_000_000)
    oferta_hasta: date | None = None
    stock: int | None = Field(default=None, ge=0, le=1_000_000)
    sku: str | None = Field(default=None, max_length=40)
    activo: bool = True

    @model_validator(mode="after")
    def revisar(self):
        if self.precio_oferta is not None and self.precio_oferta >= self.precio:
            raise ValueError("La oferta tiene que ser menor que el precio")
        if self.precio_oferta is None:
            self.oferta_hasta = None
        return self


def _fila(d: DatosProducto) -> dict:
    fila = d.model_dump(mode="json")
    for campo in ("nombre", "marca", "descripcion", "sku"):
        if isinstance(fila[campo], str):
            fila[campo] = fila[campo].strip() or None
    if not fila["nombre"]:
        raise HTTPException(422, "Falta el nombre")
    return fila


def _del_prestador(prestador_id: str, producto_id: str) -> None:
    res = (
        sb_servicio().table("productos").select("id")
        .eq("id", producto_id).eq("prestador_id", prestador_id).limit(1).execute()
    )
    if not res.data:
        raise HTTPException(404, "Ese producto no es de este negocio")


def _sku_libre(prestador_id: str, sku: str | None, salvo: str | None = None) -> None:
    if not sku:
        return
    q = sb_servicio().table("productos").select("id").eq("prestador_id", prestador_id).eq("sku", sku)
    if salvo:
        q = q.neq("id", salvo)
    if q.limit(1).execute().data:
        raise HTTPException(409, f"Ya tenés otro producto con el código {sku}")


@router.get("")
def listar(prestador_id: UUID, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    _exigir_rol(usuario, pid, {"titular", "profesional", "recepcion"})
    return (
        sb_servicio().table("productos").select(CAMPOS)
        .eq("prestador_id", pid).order("activo", desc=True).order("categoria").order("nombre")
        .limit(MAXIMO).execute().data
    )


@router.post("", status_code=201)
def crear(prestador_id: UUID, datos: DatosProducto, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    _exigir_rol(usuario, pid, EDITAN)
    cantidad = sb_servicio().table("productos").select("id", count="exact").eq("prestador_id", pid).execute().count
    if (cantidad or 0) >= MAXIMO:
        raise HTTPException(400, f"Llegaste al máximo de {MAXIMO} productos")
    fila = _fila(datos)
    _sku_libre(pid, fila["sku"])
    return sb_servicio().table("productos").insert({**fila, "prestador_id": pid}).execute().data[0]


@router.put("/{producto_id}")
def editar(prestador_id: UUID, producto_id: UUID, datos: DatosProducto, usuario: dict = Depends(usuario_actual)):
    pid, prid = str(prestador_id), str(producto_id)
    _exigir_rol(usuario, pid, EDITAN)
    _del_prestador(pid, prid)
    fila = _fila(datos)
    _sku_libre(pid, fila["sku"], prid)
    return (
        sb_servicio().table("productos").update(fila)
        .eq("id", prid).eq("prestador_id", pid).execute().data[0]
    )


class AjusteStock(BaseModel):
    stock: int | None = Field(default=None, ge=0, le=1_000_000)


@router.put("/{producto_id}/stock")
def cambiar_stock(prestador_id: UUID, producto_id: UUID, datos: AjusteStock, usuario: dict = Depends(usuario_actual)):
    pid, prid = str(prestador_id), str(producto_id)
    _exigir_rol(usuario, pid, EDITAN)
    _del_prestador(pid, prid)
    return (
        sb_servicio().table("productos").update({"stock": datos.stock})
        .eq("id", prid).eq("prestador_id", pid).execute().data[0]
    )


@router.delete("/{producto_id}")
def borrar(prestador_id: UUID, producto_id: UUID, usuario: dict = Depends(usuario_actual)):
    pid, prid = str(prestador_id), str(producto_id)
    _exigir_rol(usuario, pid, {"titular"})
    _del_prestador(pid, prid)
    sb_servicio().table("productos").delete().eq("id", prid).eq("prestador_id", pid).execute()
    return {"borrado": True}


def precio_vigente(p: dict, hoy: date) -> float:
    oferta, hasta = p.get("precio_oferta"), p.get("oferta_hasta")
    if oferta is not None and (hasta is None or date.fromisoformat(str(hasta)[:10]) >= hoy):
        return float(oferta)
    return float(p["precio"])


def publicar(p: dict, hoy: date) -> dict:
    vigente = precio_vigente(p, hoy)
    en_oferta = vigente < float(p["precio"])
    stock = p.get("stock")
    salida = {
        k: p.get(k)
        for k in ("id", "nombre", "marca", "categoria", "especie", "etapa", "presentacion_kg", "proteina_pct", "grasa_pct", "descripcion")
    }
    salida.update(
        precio=float(p["precio"]),
        precio_final=vigente,
        en_oferta=en_oferta,
        oferta_hasta=p.get("oferta_hasta") if en_oferta else None,
        disponible=stock is None or stock > 0,
        ultimas=stock is not None and 0 < stock <= 3,
    )
    kg = p.get("presentacion_kg")
    salida["precio_kg"] = round(vigente / float(kg), 2) if kg else None
    prot = p.get("proteina_pct")
    if kg and prot is not None and vigente > 0:
        salida["proteina_por_mil"] = round(float(prot) * 10 * float(kg) / vigente * 1000, 1)
    else:
        salida["proteina_por_mil"] = None
    return salida
