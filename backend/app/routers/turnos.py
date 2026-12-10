from datetime import date, datetime, time, timedelta
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, field_validator

from avisos import ZONA, avisos_de_turno_nuevo, cancelar_pendientes_de_turno, encolar_turno, programar_recordatorio
from deps import TODOS_LOS_ROLES, exigir_rol, usuario_actual
from routers.pacientes import paciente_del_prestador
from supabase_cliente import sb_servicio

router = APIRouter(prefix="/prestadores/{prestador_id}/turnos", tags=["turnos"])

ESTADOS_ACTIVOS = ["pedido", "confirmado"]
SELECT_TURNO = (
    "id, prestador_id, mascota_id, servicio_id, profesional_id, inicio, fin, estado, origen, motivo, notas, "
    "mascota:mascotas(nombre, especie), servicio:servicios(nombre, duracion_min), "
    "profesional:usuarios!turnos_profesional_id_fkey(nombre, email)"
)


class DatosTurno(BaseModel):
    mascota_id: UUID
    servicio_id: UUID | None = None
    profesional_id: UUID | None = None
    inicio: datetime
    duracion_min: int | None = Field(default=None, ge=5, le=600)
    motivo: str | None = Field(default=None, max_length=300)
    notas: str | None = Field(default=None, max_length=1000)

    @field_validator("inicio")
    @classmethod
    def _con_zona(cls, v: datetime) -> datetime:
        return v if v.tzinfo else v.replace(tzinfo=ZONA)


class CambioEstado(BaseModel):
    estado: Literal["pedido", "confirmado", "atendido", "ausente", "cancelado"]


def _negocio(pid: str) -> str:
    return sb_servicio().table("prestadores").select("nombre").eq("id", pid).limit(1).execute().data[0]["nombre"]


def _turno(pid: str, tid: str) -> dict:
    res = sb_servicio().table("turnos").select(SELECT_TURNO).eq("id", tid).eq("prestador_id", pid).limit(1).execute().data
    if not res:
        raise HTTPException(404, "No existe ese turno")
    return res[0]


def _validar(pid: str, d: DatosTurno, excluir: str | None = None) -> tuple[dict, datetime, datetime]:
    sb = sb_servicio()
    paciente = paciente_del_prestador(pid, str(d.mascota_id))
    duracion = d.duracion_min
    if d.servicio_id:
        s = sb.table("servicios").select("duracion_min").eq("id", str(d.servicio_id)).eq("prestador_id", pid).limit(1).execute().data
        if not s:
            raise HTTPException(400, "Ese servicio no es de este negocio")
        duracion = duracion or s[0]["duracion_min"]
    duracion = duracion or 30
    if d.profesional_id:
        m = (
            sb.table("prestador_miembros").select("rol").eq("prestador_id", pid)
            .eq("usuario_id", str(d.profesional_id)).eq("activo", True).limit(1).execute().data
        )
        if not m or m[0]["rol"] not in ("titular", "profesional"):
            raise HTTPException(400, "Esa persona no atiende en este negocio")
    inicio = d.inicio
    fin = inicio + timedelta(minutes=duracion)
    if d.profesional_id:
        q = (
            sb.table("turnos").select("id, inicio, mascota:mascotas(nombre)")
            .eq("prestador_id", pid).eq("profesional_id", str(d.profesional_id))
            .in_("estado", ESTADOS_ACTIVOS)
            .lt("inicio", fin.isoformat()).gt("fin", inicio.isoformat())
        )
        if excluir:
            q = q.neq("id", excluir)
        choque = q.limit(1).execute().data
        if choque:
            hora = datetime.fromisoformat(choque[0]["inicio"]).astimezone(ZONA).strftime("%H:%M")
            nombre = (choque[0].get("mascota") or {}).get("nombre", "otra mascota")
            raise HTTPException(409, f"Se superpone con el turno de {nombre} a las {hora} del mismo profesional")
    return paciente, inicio, fin


@router.get("")
def listar(
    prestador_id: UUID,
    desde: date = Query(...),
    hasta: date | None = None,
    usuario: dict = Depends(usuario_actual),
):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, TODOS_LOS_ROLES)
    hasta = hasta or desde
    if hasta < desde or (hasta - desde).days > 31:
        raise HTTPException(400, "El rango tiene que ser de hasta 31 días")
    ini = datetime.combine(desde, time.min, ZONA)
    fin = datetime.combine(hasta + timedelta(days=1), time.min, ZONA)
    return (
        sb_servicio().table("turnos").select(SELECT_TURNO)
        .eq("prestador_id", pid).gte("inicio", ini.isoformat()).lt("inicio", fin.isoformat())
        .order("inicio").execute().data
    )


@router.post("", status_code=201)
def crear(prestador_id: UUID, datos: DatosTurno, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, TODOS_LOS_ROLES)
    paciente, inicio, fin = _validar(pid, datos)
    nuevo = (
        sb_servicio().table("turnos").insert({
            "prestador_id": pid,
            "mascota_id": str(datos.mascota_id),
            "servicio_id": str(datos.servicio_id) if datos.servicio_id else None,
            "profesional_id": str(datos.profesional_id) if datos.profesional_id else None,
            "inicio": inicio.isoformat(),
            "fin": fin.isoformat(),
            "estado": "confirmado",
            "origen": "clinica",
            "motivo": (datos.motivo or "").strip() or None,
            "notas": (datos.notas or "").strip() or None,
            "creado_por": usuario["id"],
        }).execute().data[0]
    )
    avisos_de_turno_nuevo(nuevo, paciente["mascota"]["nombre"], _negocio(pid))
    return _turno(pid, nuevo["id"])


@router.put("/{turno_id}")
def reprogramar(prestador_id: UUID, turno_id: UUID, datos: DatosTurno, usuario: dict = Depends(usuario_actual)):
    pid, tid = str(prestador_id), str(turno_id)
    exigir_rol(usuario, pid, TODOS_LOS_ROLES)
    actual = _turno(pid, tid)
    if actual["estado"] not in ESTADOS_ACTIVOS:
        raise HTTPException(400, "Solo se pueden cambiar turnos pedidos o confirmados")
    paciente, inicio, fin = _validar(pid, datos, excluir=tid)
    sb_servicio().table("turnos").update({
        "mascota_id": str(datos.mascota_id),
        "servicio_id": str(datos.servicio_id) if datos.servicio_id else None,
        "profesional_id": str(datos.profesional_id) if datos.profesional_id else None,
        "inicio": inicio.isoformat(),
        "fin": fin.isoformat(),
        "motivo": (datos.motivo or "").strip() or None,
        "notas": (datos.notas or "").strip() or None,
    }).eq("id", tid).execute()
    nuevo = _turno(pid, tid)
    if datetime.fromisoformat(actual["inicio"]) != datetime.fromisoformat(nuevo["inicio"]):
        cancelar_pendientes_de_turno(tid)
        negocio = _negocio(pid)
        encolar_turno("turno_reprogramado", nuevo, paciente["mascota"]["nombre"], negocio)
        programar_recordatorio(nuevo, paciente["mascota"]["nombre"], negocio)
    return nuevo


@router.post("/{turno_id}/estado")
def cambiar_estado(prestador_id: UUID, turno_id: UUID, datos: CambioEstado, usuario: dict = Depends(usuario_actual)):
    pid, tid = str(prestador_id), str(turno_id)
    exigir_rol(usuario, pid, TODOS_LOS_ROLES)
    actual = _turno(pid, tid)
    if actual["estado"] == datos.estado:
        return actual
    sb_servicio().table("turnos").update({"estado": datos.estado}).eq("id", tid).execute()
    if datos.estado not in ESTADOS_ACTIVOS:
        cancelar_pendientes_de_turno(tid)
    if datos.estado == "cancelado" and datetime.fromisoformat(actual["inicio"]) > datetime.now(ZONA):
        encolar_turno("turno_cancelado", actual, (actual.get("mascota") or {}).get("nombre", "tu mascota"), _negocio(pid))
    return _turno(pid, tid)
