from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, model_validator

from deps import rol_en_prestador, usuario_actual
from supabase_cliente import sb_servicio

router = APIRouter(prefix="/prestadores/{prestador_id}/servicios", tags=["servicios"])

CAMPOS = "id, nombre, descripcion, categoria, duracion_min, precio, activo, modalidad, unidad_precio, capacidad"


class DatosServicio(BaseModel):
    nombre: str = Field(min_length=2, max_length=120)
    descripcion: str | None = Field(default=None, max_length=500)
    categoria: str | None = Field(default=None, max_length=60)
    duracion_min: int = Field(default=30, ge=5, le=600)
    precio: float | None = Field(default=None, ge=0, le=100_000_000)
    activo: bool = True
    modalidad: Literal["turno", "estadia"] = "turno"
    unidad_precio: Literal["servicio", "hora", "noche", "dia"] = "servicio"
    capacidad: int | None = Field(default=None, ge=1, le=200)

    @model_validator(mode="after")
    def revisar(self):
        if self.modalidad == "estadia":
            if self.unidad_precio not in ("noche", "dia"):
                raise ValueError("Una estadía se cobra por noche o por día")
            if not self.capacidad:
                raise ValueError("Indicá cuántas mascotas podés recibir a la vez")
        else:
            self.capacidad = None
            if self.unidad_precio in ("noche", "dia"):
                self.unidad_precio = "servicio"
        return self


def _exigir_rol(usuario: dict, prestador_id: str, roles: set[str]) -> None:
    if usuario.get("rol") == "admin":
        return
    if rol_en_prestador(usuario["id"], prestador_id) not in roles:
        raise HTTPException(403, "No tenés permiso sobre este negocio")


def _fila(d: DatosServicio) -> dict:
    fila = d.model_dump()
    fila["nombre"] = fila["nombre"].strip()
    return fila


def _del_prestador(prestador_id: str, servicio_id: str) -> None:
    res = (
        sb_servicio().table("servicios").select("id")
        .eq("id", servicio_id).eq("prestador_id", prestador_id).limit(1).execute()
    )
    if not res.data:
        raise HTTPException(404, "Ese servicio no es de este negocio")


@router.get("")
def listar(prestador_id: UUID, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    _exigir_rol(usuario, pid, {"titular", "profesional", "recepcion"})
    return (
        sb_servicio().table("servicios").select(CAMPOS)
        .eq("prestador_id", pid).order("activo", desc=True).order("nombre").execute().data
    )


@router.post("", status_code=201)
def crear(prestador_id: UUID, datos: DatosServicio, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    _exigir_rol(usuario, pid, {"titular"})
    cantidad = sb_servicio().table("servicios").select("id", count="exact").eq("prestador_id", pid).execute().count
    if (cantidad or 0) >= 200:
        raise HTTPException(400, "Llegaste al máximo de 200 servicios")
    return sb_servicio().table("servicios").insert({**_fila(datos), "prestador_id": pid}).execute().data[0]


@router.put("/{servicio_id}")
def editar(prestador_id: UUID, servicio_id: UUID, datos: DatosServicio, usuario: dict = Depends(usuario_actual)):
    pid, sid = str(prestador_id), str(servicio_id)
    _exigir_rol(usuario, pid, {"titular"})
    _del_prestador(pid, sid)
    return (
        sb_servicio().table("servicios").update(_fila(datos))
        .eq("id", sid).eq("prestador_id", pid).execute().data[0]
    )


@router.delete("/{servicio_id}")
def borrar(prestador_id: UUID, servicio_id: UUID, usuario: dict = Depends(usuario_actual)):
    pid, sid = str(prestador_id), str(servicio_id)
    _exigir_rol(usuario, pid, {"titular"})
    _del_prestador(pid, sid)
    sb_servicio().table("servicios").delete().eq("id", sid).eq("prestador_id", pid).execute()
    return {"borrado": True}
