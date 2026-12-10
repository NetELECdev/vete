from datetime import datetime, timedelta
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator, model_validator

from archivos import con_foto
from avisos import ZONA, avisar_negocio_turno_online, avisos_de_turno_nuevo
from deps import Limitador, usuario_actual
from disponibilidad import libres_para
from routers.publico import prestador_para_reservas, servicio_para_reservas
from supabase_cliente import sb_servicio

router = APIRouter(tags=["reservas"])

limitar_reservas = Limitador(10, 3600, "Hiciste muchas reservas seguidas. Probá más tarde")
MAX_TURNOS_FUTUROS_POR_NEGOCIO = 3


class MascotaNueva(BaseModel):
    nombre: str = Field(min_length=1, max_length=60)
    especie: Literal["perro", "gato", "ave", "conejo", "roedor", "reptil", "otro"]


class Reserva(BaseModel):
    prestador_id: UUID
    servicio_id: UUID
    inicio: datetime
    mascota_id: UUID | None = None
    mascota_nueva: MascotaNueva | None = None
    motivo: str | None = Field(default=None, max_length=300)

    @field_validator("inicio")
    @classmethod
    def _zona(cls, v: datetime) -> datetime:
        return v if v.tzinfo else v.replace(tzinfo=ZONA)

    @model_validator(mode="after")
    def _una_mascota(self):
        if bool(self.mascota_id) == bool(self.mascota_nueva):
            raise ValueError("Elegí una de tus mascotas o cargá una nueva")
        return self


def _mis_mascotas(usuario_id: str) -> list[dict]:
    filas = (
        sb_servicio().table("mascota_tutores")
        .select("rol, mascota:mascotas(id, nombre, especie, raza, fallecida_en, foto_url)")
        .eq("usuario_id", usuario_id).eq("estado", "activo").execute().data
    )
    return sorted(
        [{**f["mascota"], "mi_rol": f["rol"]} for f in filas if f.get("mascota") and not f["mascota"].get("fallecida_en")],
        key=lambda m: m["nombre"].lower(),
    )


def _mis_mascotas_con_foto(usuario_id: str) -> list[dict]:
    return con_foto(_mis_mascotas(usuario_id))


@router.get("/mis-mascotas")
def mis_mascotas(usuario: dict = Depends(usuario_actual)):
    return _mis_mascotas_con_foto(usuario["id"])


@router.post("/reservas", status_code=201, dependencies=[Depends(limitar_reservas)])
def reservar(datos: Reserva, usuario: dict = Depends(usuario_actual)):
    if not usuario.get("telefono") and not usuario.get("email"):
        raise HTTPException(400, "Cargá tu celular en Mi cuenta para poder reservar")
    sb = sb_servicio()
    pid = str(datos.prestador_id)
    prestador = prestador_para_reservas(pid)
    servicio = servicio_para_reservas(pid, str(datos.servicio_id))

    libres = libres_para(prestador, servicio, datos.inicio.astimezone(ZONA).date())
    elegido = next((p for t, p in libres if t == datos.inicio), "no")
    if elegido == "no":
        raise HTTPException(409, "Ese horario ya no está libre. Elegí otro")

    ahora = datetime.now(ZONA).isoformat()
    futuros = (
        sb.table("turnos").select("id", count="exact")
        .eq("prestador_id", pid).eq("creado_por", usuario["id"]).in_("estado", ["pedido", "confirmado"])
        .gt("inicio", ahora).execute().count or 0
    )
    if futuros >= MAX_TURNOS_FUTUROS_POR_NEGOCIO:
        raise HTTPException(400, "Ya tenés varios turnos pendientes en este lugar")

    if datos.mascota_id:
        mid = str(datos.mascota_id)
        if mid not in {m["id"] for m in _mis_mascotas(usuario["id"])}:
            raise HTTPException(403, "Esa mascota no está a tu nombre")
        nombre_mascota = next(m["nombre"] for m in _mis_mascotas(usuario["id"]) if m["id"] == mid)
    else:
        nueva = sb.table("mascotas").insert({
            "nombre": datos.mascota_nueva.nombre.strip(),
            "especie": datos.mascota_nueva.especie,
            "creado_por": usuario["id"],
        }).execute().data[0]
        mid = nueva["id"]
        nombre_mascota = nueva["nombre"]
        sb.table("mascota_tutores").insert({
            "mascota_id": mid, "usuario_id": usuario["id"], "rol": "titular", "estado": "activo",
        }).execute()

    ya_paciente = sb.table("pacientes").select("id").eq("prestador_id", pid).eq("mascota_id", mid).limit(1).execute().data
    if not ya_paciente:
        sb.table("pacientes").insert({"prestador_id": pid, "mascota_id": mid}).execute()

    turno = sb.table("turnos").insert({
        "prestador_id": pid,
        "mascota_id": mid,
        "servicio_id": servicio["id"],
        "profesional_id": elegido,
        "inicio": datos.inicio.isoformat(),
        "fin": (datos.inicio + timedelta(minutes=servicio["duracion_min"])).isoformat(),
        "estado": "confirmado",
        "origen": "tutor",
        "motivo": (datos.motivo or "").strip() or None,
        "creado_por": usuario["id"],
    }).execute().data[0]

    avisos_de_turno_nuevo(turno, nombre_mascota, prestador["nombre"])
    avisar_negocio_turno_online(turno, nombre_mascota, usuario.get("nombre") or usuario.get("email") or "Un tutor")
    return {
        "id": turno["id"],
        "inicio": turno["inicio"],
        "negocio": prestador["nombre"],
        "servicio": servicio["nombre"],
        "mascota": nombre_mascota,
    }
