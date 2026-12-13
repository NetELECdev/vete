from datetime import datetime, timedelta, timezone
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, model_validator

from deps import TODOS_LOS_ROLES, exigir_rol, usuario_actual
from supabase_cliente import sb_servicio

router = APIRouter(tags=["calificaciones"])

DIAS_PARA_CALIFICAR = 60
DIAS_PARA_EDITAR = 30
Tipo = Literal["turno", "estadia"]


def _fecha(v: str) -> datetime:
    d = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def _referencia(pid: str, tipo: str, ref_id: str) -> dict:
    sb = sb_servicio()
    ahora = datetime.now(timezone.utc)
    if tipo == "turno":
        res = sb.table("turnos").select("id, prestador_id, mascota_id, inicio, estado").eq("id", ref_id).limit(1).execute().data
        if not res or res[0]["prestador_id"] != pid:
            raise HTTPException(404, "No encontramos ese turno")
        t = res[0]
        if t["estado"] not in ("atendido", "ausente"):
            raise HTTPException(409, "Se califica cuando el turno ya fue atendido o la persona no vino")
        cuando = _fecha(t["inicio"])
        tutor = (
            sb.table("mascota_tutores").select("usuario_id, usuario:usuarios(nombre)")
            .eq("mascota_id", t["mascota_id"]).eq("rol", "titular").eq("estado", "activo").limit(1).execute().data
        )
        if not tutor or not tutor[0].get("usuario_id"):
            raise HTTPException(409, "Esta mascota no tiene un tutor con cuenta en Vete")
        usuario_id, nombre = tutor[0]["usuario_id"], (tutor[0].get("usuario") or {}).get("nombre")
    else:
        res = (
            sb.table("estadias").select("id, prestador_id, usuario_id, hasta, estado, usuario:usuarios(nombre)")
            .eq("id", ref_id).limit(1).execute().data
        )
        if not res or res[0]["prestador_id"] != pid:
            raise HTTPException(404, "No encontramos esa estadía")
        e = res[0]
        if e["estado"] != "finalizada":
            raise HTTPException(409, "Se califica cuando la estadía terminó")
        if not e.get("usuario_id"):
            raise HTTPException(409, "Esta reserva no tiene un tutor con cuenta en Vete")
        cuando = _fecha(f"{e['hasta']}T23:59:00-03:00")
        usuario_id, nombre = e["usuario_id"], (e.get("usuario") or {}).get("nombre")
    if ahora - cuando > timedelta(days=DIAS_PARA_CALIFICAR):
        raise HTTPException(409, f"Se puede calificar hasta {DIAS_PARA_CALIFICAR} días después")
    return {"usuario_id": usuario_id, "nombre": nombre}


def _existente(tipo: str, ref_id: str) -> dict | None:
    res = (
        sb_servicio().table("tutor_calificaciones").select("id, puntaje, comentario, creado_en")
        .eq(f"{tipo}_id", ref_id).limit(1).execute().data
    )
    return res[0] if res else None


@router.get("/prestadores/{prestador_id}/calificaciones/{tipo}/{ref_id}")
def ver(prestador_id: UUID, tipo: Tipo, ref_id: UUID, usuario: dict = Depends(usuario_actual)):
    pid, rid = str(prestador_id), str(ref_id)
    exigir_rol(usuario, pid, TODOS_LOS_ROLES)
    try:
        ref = _referencia(pid, tipo, rid)
    except HTTPException as e:
        return {"se_puede": False, "motivo": e.detail, "calificacion": _existente(tipo, rid), "tutor": None}
    actual = _existente(tipo, rid)
    editable = not actual or datetime.now(timezone.utc) - _fecha(actual["creado_en"]) <= timedelta(days=DIAS_PARA_EDITAR)
    return {"se_puede": editable, "motivo": None if editable else "Ya pasó el plazo para cambiarla", "calificacion": actual, "tutor": ref["nombre"]}


class Calificacion(BaseModel):
    puntaje: int = Field(ge=1, le=5)
    comentario: str | None = Field(default=None, max_length=300)

    @model_validator(mode="after")
    def limpiar(self):
        self.comentario = (self.comentario or "").strip() or None
        return self


@router.put("/prestadores/{prestador_id}/calificaciones/{tipo}/{ref_id}")
def calificar(prestador_id: UUID, tipo: Tipo, ref_id: UUID, datos: Calificacion, usuario: dict = Depends(usuario_actual)):
    pid, rid = str(prestador_id), str(ref_id)
    exigir_rol(usuario, pid, TODOS_LOS_ROLES)
    ref = _referencia(pid, tipo, rid)
    sb = sb_servicio()
    actual = _existente(tipo, rid)
    cambios = {"puntaje": datos.puntaje, "comentario": datos.comentario, "calificado_por": usuario["id"]}
    if actual:
        if datetime.now(timezone.utc) - _fecha(actual["creado_en"]) > timedelta(days=DIAS_PARA_EDITAR):
            raise HTTPException(409, "Ya pasó el plazo para cambiarla")
        sb.table("tutor_calificaciones").update(cambios).eq("id", actual["id"]).execute()
    else:
        try:
            sb.table("tutor_calificaciones").insert({
                **cambios, "prestador_id": pid, "usuario_id": ref["usuario_id"], f"{tipo}_id": rid,
            }).execute()
        except Exception as e:
            if "duplicate" in str(e).lower() or "unique" in str(e).lower():
                raise HTTPException(409, "Alguien del equipo ya la calificó. Recargá")
            raise
    return _existente(tipo, rid)


def antecedentes(usuario_id: str) -> dict:
    return sb_servicio().rpc("antecedentes_tutor", {"p_usuario": usuario_id}).execute().data or {}


@router.get("/mis-antecedentes")
def mis_antecedentes(usuario: dict = Depends(usuario_actual)):
    recibidas = (
        sb_servicio().table("tutor_calificaciones")
        .select("id, puntaje, comentario, creado_en, negocio:prestadores(id, nombre, tipo)")
        .eq("usuario_id", usuario["id"]).order("creado_en", desc=True).limit(50).execute().data
    )
    return {"resumen": antecedentes(usuario["id"]), "calificaciones": recibidas}
