from datetime import date, datetime, timezone
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, EmailStr, Field, model_validator

from deps import TODOS_LOS_ROLES, exigir_rol, usuario_actual
from supabase_cliente import sb_servicio

router = APIRouter(prefix="/prestadores/{prestador_id}/pacientes", tags=["pacientes"])

CAMPOS_MASCOTA = "id, nombre, especie, raza, sexo, fecha_nacimiento, nacimiento_aproximado, castrada, microchip, color, senas, fallecida_en"


class DatosMascota(BaseModel):
    nombre: str = Field(min_length=1, max_length=60)
    especie: Literal["perro", "gato", "ave", "conejo", "roedor", "reptil", "otro"]
    raza: str | None = Field(default=None, max_length=60)
    sexo: Literal["macho", "hembra", "desconocido"] = "desconocido"
    fecha_nacimiento: date | None = None
    nacimiento_aproximado: bool = False
    castrada: bool | None = None
    microchip: str | None = Field(default=None, pattern=r"^\d{9,15}$")
    color: str | None = Field(default=None, max_length=60)
    senas: str | None = Field(default=None, max_length=300)


class DatosTutor(BaseModel):
    nombre: str = Field(min_length=2, max_length=80)
    email: EmailStr | None = None
    telefono: str | None = Field(default=None, pattern=r"^\+[1-9]\d{7,14}$")
    whatsapp_acepta: bool = False

    @model_validator(mode="after")
    def _contacto(self):
        if not self.email and not self.telefono:
            raise ValueError("Cargá al menos un email o un celular del tutor")
        if self.whatsapp_acepta and not self.telefono:
            raise ValueError("Para avisos por WhatsApp hace falta el celular")
        return self


class NuevoPaciente(BaseModel):
    mascota: DatosMascota
    tutor: DatosTutor
    numero_historia: str | None = Field(default=None, max_length=30)
    notas: str | None = Field(default=None, max_length=1000)


def _limpio(d: BaseModel) -> dict:
    out = d.model_dump(mode="json")
    return {k: (v.strip() or None) if isinstance(v, str) else v for k, v in out.items()}


def _fila_tutor(t: DatosTutor, anterior_acepta: bool = False) -> dict:
    fila = {
        "nombre_contacto": t.nombre.strip(),
        "email_contacto": t.email.lower() if t.email else None,
        "telefono_contacto": t.telefono,
        "whatsapp_acepta": t.whatsapp_acepta,
    }
    if t.whatsapp_acepta and not anterior_acepta:
        fila["whatsapp_acepta_en"] = datetime.now(timezone.utc).isoformat()
    if not t.whatsapp_acepta:
        fila["whatsapp_acepta_en"] = None
    return fila


def _armar(p: dict) -> dict:
    m = p.get("mascota") or {}
    tutores = [t for t in (m.pop("tutores", None) or []) if t["rol"] == "titular" and t["estado"] != "revocado"]
    t = tutores[0] if tutores else {}
    u = t.get("usuario") or {}
    return {
        "paciente_id": p["id"],
        "numero_historia": p.get("numero_historia"),
        "notas": p.get("notas"),
        "mascota": m,
        "tutor": {
            "nombre": u.get("nombre") or t.get("nombre_contacto"),
            "email": u.get("email") or t.get("email_contacto"),
            "telefono": u.get("telefono") or t.get("telefono_contacto"),
            "whatsapp_acepta": bool(u.get("whatsapp_acepta") if u else t.get("whatsapp_acepta")),
            "tiene_cuenta": bool(t.get("usuario_id")),
        },
    }


SELECT_PACIENTE = (
    f"id, numero_historia, notas, activo, mascota:mascotas({CAMPOS_MASCOTA}, "
    "tutores:mascota_tutores(rol, estado, usuario_id, nombre_contacto, email_contacto, telefono_contacto, whatsapp_acepta, "
    "usuario:usuarios!mascota_tutores_usuario_id_fkey(nombre, email, telefono, whatsapp_acepta)))"
)


def paciente_del_prestador(prestador_id: str, mascota_id: str) -> dict:
    res = (
        sb_servicio().table("pacientes").select(SELECT_PACIENTE)
        .eq("prestador_id", prestador_id).eq("mascota_id", mascota_id).limit(1).execute().data
    )
    if not res:
        raise HTTPException(404, "Esa mascota no es paciente de este negocio")
    return _armar(res[0])


@router.get("")
def listar(prestador_id: UUID, q: str | None = Query(default=None, max_length=60), usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, TODOS_LOS_ROLES)
    filas = (
        sb_servicio().table("pacientes").select(SELECT_PACIENTE)
        .eq("prestador_id", pid).eq("activo", True).order("creado_en", desc=True).limit(500).execute().data
    )
    lista = [_armar(f) for f in filas]
    if q and q.strip():
        t = q.strip().lower()
        lista = [
            p for p in lista
            if t in (p["mascota"].get("nombre") or "").lower()
            or t in (p["tutor"].get("nombre") or "").lower()
            or t in (p["mascota"].get("microchip") or "")
            or t in (p["tutor"].get("telefono") or "")
        ]
    return sorted(lista, key=lambda p: (p["mascota"].get("nombre") or "").lower())


@router.post("", status_code=201)
def crear(prestador_id: UUID, datos: NuevoPaciente, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, TODOS_LOS_ROLES)
    sb = sb_servicio()
    mascota = _limpio(datos.mascota)
    if mascota.get("microchip"):
        ya = sb.table("mascotas").select("id").eq("microchip", mascota["microchip"]).limit(1).execute().data
        if ya:
            raise HTTPException(409, "Ya hay una mascota con ese microchip en Vete")
    nueva = sb.table("mascotas").insert({**mascota, "creado_por": usuario["id"]}).execute().data[0]
    try:
        sb.table("mascota_tutores").insert(
            {**_fila_tutor(datos.tutor), "mascota_id": nueva["id"], "rol": "titular", "estado": "invitado", "invitado_por": usuario["id"]}
        ).execute()
        sb.table("pacientes").insert({
            "prestador_id": pid,
            "mascota_id": nueva["id"],
            "numero_historia": (datos.numero_historia or "").strip() or None,
            "notas": (datos.notas or "").strip() or None,
        }).execute()
    except Exception:
        sb.table("mascotas").delete().eq("id", nueva["id"]).execute()
        raise
    return paciente_del_prestador(pid, nueva["id"])


@router.get("/{mascota_id}")
def ver(prestador_id: UUID, mascota_id: UUID, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, TODOS_LOS_ROLES)
    return paciente_del_prestador(pid, str(mascota_id))


@router.put("/{mascota_id}")
def editar(prestador_id: UUID, mascota_id: UUID, datos: NuevoPaciente, usuario: dict = Depends(usuario_actual)):
    pid, mid = str(prestador_id), str(mascota_id)
    exigir_rol(usuario, pid, TODOS_LOS_ROLES)
    actual = paciente_del_prestador(pid, mid)
    sb = sb_servicio()
    mascota = _limpio(datos.mascota)
    if mascota.get("microchip"):
        ya = sb.table("mascotas").select("id").eq("microchip", mascota["microchip"]).neq("id", mid).limit(1).execute().data
        if ya:
            raise HTTPException(409, "Ya hay otra mascota con ese microchip en Vete")
    sb.table("mascotas").update(mascota).eq("id", mid).execute()
    if not actual["tutor"]["tiene_cuenta"]:
        sb.table("mascota_tutores").update(_fila_tutor(datos.tutor, actual["tutor"]["whatsapp_acepta"])).eq(
            "mascota_id", mid
        ).eq("rol", "titular").neq("estado", "revocado").execute()
    sb.table("pacientes").update({
        "numero_historia": (datos.numero_historia or "").strip() or None,
        "notas": (datos.notas or "").strip() or None,
    }).eq("prestador_id", pid).eq("mascota_id", mid).execute()
    return paciente_del_prestador(pid, mid)
