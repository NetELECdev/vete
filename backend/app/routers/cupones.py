import re
from collections import defaultdict
from datetime import date
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator, model_validator

from deps import TODOS_LOS_ROLES, exigir_rol, usuario_actual
from supabase_cliente import sb_servicio

router = APIRouter(tags=["cupones y puntos"])

CAMPOS = "id, codigo, descripcion, tipo, valor, minimo_compra, desde, hasta, usos_maximos, usos_por_cliente, publico, activo, creado_en"


class DatosCupon(BaseModel):
    codigo: str = Field(min_length=3, max_length=20)
    descripcion: str | None = Field(default=None, max_length=200)
    tipo: Literal["porcentaje", "monto"]
    valor: float = Field(gt=0, le=100_000_000)
    minimo_compra: float = Field(default=0, ge=0, le=100_000_000)
    desde: date | None = None
    hasta: date | None = None
    usos_maximos: int | None = Field(default=None, ge=1, le=1_000_000)
    usos_por_cliente: int = Field(default=1, ge=1, le=100)
    publico: bool = False
    activo: bool = True

    @field_validator("codigo")
    @classmethod
    def normalizar(cls, v: str) -> str:
        v = v.strip().upper()
        if not re.fullmatch(r"[A-Z0-9_-]{3,20}", v):
            raise ValueError("El código va con letras, números, guiones (3 a 20, sin espacios)")
        return v

    @model_validator(mode="after")
    def revisar(self):
        if self.tipo == "porcentaje" and self.valor > 90:
            raise ValueError("El descuento puede ser de hasta 90%")
        if self.desde and self.hasta and self.hasta < self.desde:
            raise ValueError("La fecha de fin es anterior a la de inicio")
        self.descripcion = (self.descripcion or "").strip() or None
        return self


def _usos(cupon_ids: list[str]) -> dict[str, int]:
    if not cupon_ids:
        return {}
    filas = (
        sb_servicio().table("pedidos").select("cupon_id")
        .in_("cupon_id", cupon_ids).neq("estado", "cancelado").limit(10000).execute().data
    )
    cuenta: dict[str, int] = defaultdict(int)
    for f in filas:
        cuenta[f["cupon_id"]] += 1
    return cuenta


def _del_prestador(pid: str, cid: str) -> None:
    if not sb_servicio().table("cupones").select("id").eq("id", cid).eq("prestador_id", pid).limit(1).execute().data:
        raise HTTPException(404, "Ese cupón no es de este negocio")


def _codigo_libre(pid: str, codigo: str, salvo: str | None = None) -> None:
    q = sb_servicio().table("cupones").select("id").eq("prestador_id", pid).eq("codigo", codigo)
    if salvo:
        q = q.neq("id", salvo)
    if q.limit(1).execute().data:
        raise HTTPException(409, f"Ya tenés un cupón {codigo}")


@router.get("/prestadores/{prestador_id}/cupones")
def listar(prestador_id: UUID, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, TODOS_LOS_ROLES)
    filas = (
        sb_servicio().table("cupones").select(CAMPOS).eq("prestador_id", pid)
        .order("activo", desc=True).order("creado_en", desc=True).limit(200).execute().data
    )
    usos = _usos([f["id"] for f in filas])
    return [{**f, "usos": usos.get(f["id"], 0)} for f in filas]


@router.post("/prestadores/{prestador_id}/cupones", status_code=201)
def crear(prestador_id: UUID, datos: DatosCupon, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, {"titular"})
    cantidad = sb_servicio().table("cupones").select("id", count="exact").eq("prestador_id", pid).execute().count
    if (cantidad or 0) >= 200:
        raise HTTPException(400, "Llegaste al máximo de 200 cupones")
    _codigo_libre(pid, datos.codigo)
    fila = sb_servicio().table("cupones").insert({**datos.model_dump(mode="json"), "prestador_id": pid}).execute().data[0]
    return {**fila, "usos": 0}


@router.put("/prestadores/{prestador_id}/cupones/{cupon_id}")
def editar(prestador_id: UUID, cupon_id: UUID, datos: DatosCupon, usuario: dict = Depends(usuario_actual)):
    pid, cid = str(prestador_id), str(cupon_id)
    exigir_rol(usuario, pid, {"titular"})
    _del_prestador(pid, cid)
    _codigo_libre(pid, datos.codigo, cid)
    fila = sb_servicio().table("cupones").update(datos.model_dump(mode="json")).eq("id", cid).execute().data[0]
    return {**fila, "usos": _usos([cid]).get(cid, 0)}


@router.delete("/prestadores/{prestador_id}/cupones/{cupon_id}")
def borrar(prestador_id: UUID, cupon_id: UUID, usuario: dict = Depends(usuario_actual)):
    pid, cid = str(prestador_id), str(cupon_id)
    exigir_rol(usuario, pid, {"titular"})
    _del_prestador(pid, cid)
    sb_servicio().table("cupones").delete().eq("id", cid).execute()
    return {"borrado": True}


class ConfigPuntos(BaseModel):
    puntos_activo: bool = False
    puntos_por_mil: int = Field(default=10, ge=1, le=1000)
    valor_punto: float = Field(default=1, gt=0, le=100_000)
    puntos_minimo_canje: int = Field(default=100, ge=1, le=1_000_000)


@router.put("/prestadores/{prestador_id}/puntos-config")
def configurar_puntos(prestador_id: UUID, datos: ConfigPuntos, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, {"titular"})
    fila = datos.model_dump()
    sb_servicio().table("prestadores").update(fila).eq("id", pid).execute()
    return sb_servicio().table("prestadores_vista").select(", ".join(fila.keys())).eq("id", pid).limit(1).execute().data[0]


@router.get("/mis-puntos")
def mis_puntos(usuario: dict = Depends(usuario_actual)):
    movs = (
        sb_servicio().table("puntos_movimientos")
        .select("id, prestador_id, tipo, puntos, detalle, creado_en")
        .eq("usuario_id", usuario["id"]).order("creado_en", desc=True).limit(2000).execute().data
    )
    if not movs:
        return []
    saldos: dict[str, int] = defaultdict(int)
    ultimos: dict[str, list] = defaultdict(list)
    for m in movs:
        saldos[m["prestador_id"]] += m["puntos"]
        if len(ultimos[m["prestador_id"]]) < 5:
            ultimos[m["prestador_id"]].append(m)
    negocios = {
        n["id"]: n for n in sb_servicio().table("prestadores")
        .select("id, nombre, valor_punto, puntos_minimo_canje, puntos_activo, es_prueba")
        .in_("id", list(saldos)).execute().data
    }
    salida = []
    for pid, saldo in saldos.items():
        n = negocios.get(pid)
        if not n:
            continue
        salida.append({
            "negocio": {"id": pid, "nombre": n["nombre"], "es_prueba": n["es_prueba"]},
            "saldo": saldo,
            "equivale": round(saldo * float(n["valor_punto"]), 2),
            "minimo_canje": n["puntos_minimo_canje"],
            "activo": n["puntos_activo"],
            "ultimos": ultimos[pid],
        })
    salida.sort(key=lambda x: -x["saldo"])
    return salida
