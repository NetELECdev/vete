import hashlib
import secrets
from datetime import datetime, timezone
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field

from config import config
from deps import Limitador, rol_en_prestador, usuario_actual
from supabase_cliente import sb_servicio

router = APIRouter(tags=["equipo"])

ROLES = Literal["titular", "profesional", "recepcion"]
limitar_invitaciones = Limitador(20, 3600, "Mandaste muchas invitaciones. Probá más tarde")
limitar_tokens = Limitador(30, 600, "Demasiados intentos con invitaciones. Esperá unos minutos")


class NuevaInvitacion(BaseModel):
    email: EmailStr
    rol: ROLES = "profesional"
    matricula: str | None = Field(default=None, max_length=40)


class CambioMiembro(BaseModel):
    rol: ROLES
    matricula: str | None = Field(default=None, max_length=40)
    activo: bool = True


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _ocultar(email: str) -> str:
    nombre, _, dominio = email.partition("@")
    return f"{nombre[:2]}{'*' * max(len(nombre) - 2, 1)}@{dominio}"


def _exigir(usuario: dict, prestador_id: str, roles: set[str]) -> None:
    if usuario.get("rol") == "admin":
        return
    if rol_en_prestador(usuario["id"], prestador_id) not in roles:
        raise HTTPException(403, "No tenés permiso sobre este negocio")


def _titulares_activos(prestador_id: str) -> int:
    return (
        sb_servicio().table("prestador_miembros").select("id", count="exact")
        .eq("prestador_id", prestador_id).eq("rol", "titular").eq("activo", True).execute().count
        or 0
    )


@router.get("/prestadores/{prestador_id}/equipo")
def ver_equipo(prestador_id: UUID, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    _exigir(usuario, pid, {"titular", "profesional", "recepcion"})
    sb = sb_servicio()
    miembros = (
        sb.table("prestador_miembros")
        .select("id, rol, matricula, activo, usuario:usuarios(id, nombre, email)")
        .eq("prestador_id", pid).order("activo", desc=True).order("rol").execute().data
    )
    invitaciones = []
    if usuario.get("rol") == "admin" or rol_en_prestador(usuario["id"], pid) == "titular":
        invitaciones = (
            sb.table("prestador_invitaciones").select("id, email, rol, matricula, vence_en, creado_en")
            .eq("prestador_id", pid).eq("estado", "pendiente")
            .gt("vence_en", datetime.now(timezone.utc).isoformat())
            .order("creado_en", desc=True).execute().data
        )
    return {"miembros": miembros, "invitaciones": invitaciones}


@router.post("/prestadores/{prestador_id}/invitaciones", status_code=201, dependencies=[Depends(limitar_invitaciones)])
def invitar(prestador_id: UUID, datos: NuevaInvitacion, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    _exigir(usuario, pid, {"titular"})
    sb = sb_servicio()
    email = datos.email.lower()
    ya = (
        sb.table("prestador_miembros").select("id, usuario:usuarios!inner(email)")
        .eq("prestador_id", pid).eq("usuario.email", email).eq("activo", True).execute().data
    )
    if ya:
        raise HTTPException(409, "Esa persona ya es parte del equipo")
    sb.table("prestador_invitaciones").update({"estado": "cancelada"}).eq("prestador_id", pid).eq(
        "email", email
    ).eq("estado", "pendiente").execute()
    token = secrets.token_urlsafe(32)
    fila = (
        sb.table("prestador_invitaciones")
        .insert({
            "prestador_id": pid,
            "email": email,
            "rol": datos.rol,
            "matricula": (datos.matricula or "").strip() or None,
            "token_hash": _hash(token),
            "invitado_por": usuario["id"],
        })
        .execute().data[0]
    )
    return {
        "id": fila["id"],
        "email": email,
        "rol": datos.rol,
        "vence_en": fila["vence_en"],
        "link": f"{config().frontend_url}/invitacion/{token}",
    }


@router.delete("/prestadores/{prestador_id}/invitaciones/{invitacion_id}")
def cancelar_invitacion(prestador_id: UUID, invitacion_id: UUID, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    _exigir(usuario, pid, {"titular"})
    sb_servicio().table("prestador_invitaciones").update({"estado": "cancelada"}).eq("id", str(invitacion_id)).eq(
        "prestador_id", pid
    ).eq("estado", "pendiente").execute()
    return {"cancelada": True}


@router.put("/prestadores/{prestador_id}/miembros/{miembro_id}")
def cambiar_miembro(prestador_id: UUID, miembro_id: UUID, datos: CambioMiembro, usuario: dict = Depends(usuario_actual)):
    pid, mid = str(prestador_id), str(miembro_id)
    _exigir(usuario, pid, {"titular"})
    sb = sb_servicio()
    actual = sb.table("prestador_miembros").select("*").eq("id", mid).eq("prestador_id", pid).limit(1).execute().data
    if not actual:
        raise HTTPException(404, "No existe ese miembro")
    m = actual[0]
    deja_de_ser_titular = m["rol"] == "titular" and m["activo"] and (datos.rol != "titular" or not datos.activo)
    if deja_de_ser_titular and _titulares_activos(pid) <= 1:
        raise HTTPException(400, "El negocio tiene que tener al menos un titular activo")
    return (
        sb.table("prestador_miembros")
        .update({"rol": datos.rol, "matricula": (datos.matricula or "").strip() or None, "activo": datos.activo})
        .eq("id", mid).execute().data[0]
    )


def _invitacion_vigente(token: str) -> dict:
    if not 20 <= len(token) <= 100:
        raise HTTPException(404, "La invitación no existe o ya no es válida")
    res = (
        sb_servicio().table("prestador_invitaciones")
        .select("id, prestador_id, email, rol, matricula, estado, vence_en, prestador:prestadores(nombre, tipo)")
        .eq("token_hash", _hash(token)).limit(1).execute().data
    )
    if not res or res[0]["estado"] != "pendiente":
        raise HTTPException(404, "La invitación no existe o ya no es válida")
    inv = res[0]
    if datetime.fromisoformat(inv["vence_en"]) < datetime.now(timezone.utc):
        raise HTTPException(410, "La invitación venció. Pedí que te manden una nueva")
    return inv


@router.get("/invitaciones/{token}", dependencies=[Depends(limitar_tokens)])
def ver_invitacion(token: str):
    inv = _invitacion_vigente(token)
    return {
        "negocio": inv["prestador"]["nombre"],
        "tipo": inv["prestador"]["tipo"],
        "rol": inv["rol"],
        "email": _ocultar(inv["email"]),
    }


@router.post("/invitaciones/{token}/aceptar", dependencies=[Depends(limitar_tokens)])
def aceptar_invitacion(token: str, usuario: dict = Depends(usuario_actual)):
    inv = _invitacion_vigente(token)
    if (usuario.get("email") or "").lower() != inv["email"].lower():
        raise HTTPException(403, f"Esta invitación es para {_ocultar(inv['email'])}. Ingresá con esa cuenta")
    sb = sb_servicio()
    existente = (
        sb.table("prestador_miembros").select("id")
        .eq("prestador_id", inv["prestador_id"]).eq("usuario_id", usuario["id"]).limit(1).execute().data
    )
    valores = {"rol": inv["rol"], "matricula": inv["matricula"], "activo": True}
    if existente:
        sb.table("prestador_miembros").update(valores).eq("id", existente[0]["id"]).execute()
    else:
        sb.table("prestador_miembros").insert(
            {**valores, "prestador_id": inv["prestador_id"], "usuario_id": usuario["id"]}
        ).execute()
    sb.table("prestador_invitaciones").update({"estado": "aceptada", "aceptada_por": usuario["id"]}).eq(
        "id", inv["id"]
    ).execute()
    return {"prestador_id": inv["prestador_id"]}
