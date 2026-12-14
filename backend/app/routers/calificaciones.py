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
            sb.table("mascota_tutores").select("usuario_id, usuario:usuarios!mascota_tutores_usuario_id_fkey(nombre)")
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


@router.get("/prestadores/{prestador_id}/calificaciones/pendientes")
def pendientes(prestador_id: UUID, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, TODOS_LOS_ROLES)
    sb = sb_servicio()
    ahora = datetime.now(timezone.utc)
    desde = (ahora - timedelta(days=DIAS_PARA_CALIFICAR)).isoformat()
    turnos = (
        sb.table("turnos").select("id, inicio, estado, mascota_id, mascota:mascotas(nombre), servicio:servicios(nombre)")
        .eq("prestador_id", pid).in_("estado", ["atendido", "ausente"]).gte("inicio", desde).lte("inicio", ahora.isoformat())
        .order("inicio", desc=True).limit(200).execute().data
    )
    estadias = (
        sb.table("estadias").select("id, desde, hasta, usuario_id, mascota:mascotas(nombre), servicio:servicios(nombre), tutor:usuarios(nombre)")
        .eq("prestador_id", pid).eq("estado", "finalizada").gte("hasta", desde[:10])
        .order("hasta", desc=True).limit(200).execute().data
    )
    hechas_t, hechas_e = set(), set()
    if turnos:
        hechas_t = {c["turno_id"] for c in sb.table("tutor_calificaciones").select("turno_id").in_("turno_id", [t["id"] for t in turnos]).execute().data}
    if estadias:
        hechas_e = {c["estadia_id"] for c in sb.table("tutor_calificaciones").select("estadia_id").in_("estadia_id", [e["id"] for e in estadias]).execute().data}
    turnos = [t for t in turnos if t["id"] not in hechas_t]
    tutores: dict[str, str | None] = {}
    if turnos:
        for v in (
            sb.table("mascota_tutores").select("mascota_id, usuario:usuarios!mascota_tutores_usuario_id_fkey(nombre, email)")
            .in_("mascota_id", list({t["mascota_id"] for t in turnos})).eq("rol", "titular").eq("estado", "activo")
            .not_.is_("usuario_id", "null").execute().data
        ):
            u = v.get("usuario") or {}
            tutores[v["mascota_id"]] = u.get("nombre") or u.get("email")
    lista = [
        {"tipo": "turno", "id": t["id"], "fecha": t["inicio"], "estado": t["estado"], "mascota": (t.get("mascota") or {}).get("nombre"),
         "servicio": (t.get("servicio") or {}).get("nombre"), "tutor": tutores[t["mascota_id"]]}
        for t in turnos if t["mascota_id"] in tutores
    ] + [
        {"tipo": "estadia", "id": e["id"], "fecha": e["hasta"], "estado": "finalizada", "mascota": (e.get("mascota") or {}).get("nombre"),
         "servicio": (e.get("servicio") or {}).get("nombre"), "tutor": (e.get("tutor") or {}).get("nombre")}
        for e in estadias if e["id"] not in hechas_e and e.get("usuario_id")
    ]
    return sorted(lista, key=lambda x: str(x["fecha"]), reverse=True)
