import logging
from datetime import date, datetime, time, timedelta, timezone
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from archivos import con_links, links_firmados
from avisos import ZONA, encolar_preventivo, pedir_resena, revisar_peso
from deps import TODOS_LOS_ROLES, exigir_rol, usuario_actual
from routers.archivos import adjuntos_para_negocio
from routers.mascotas import RangoPeso, guardar_rango
from routers.pacientes import paciente_del_prestador
from supabase_cliente import sb_servicio

router = APIRouter(prefix="/prestadores/{prestador_id}/pacientes/{mascota_id}", tags=["historia clínica"])

CLINICOS = {"titular", "profesional"}
HORAS_ANTES_PARA_ATENDER = 12

log = logging.getLogger("vete.historia")


class Receta(BaseModel):
    medicamento: str = Field(min_length=2, max_length=120)
    presentacion: str | None = Field(default=None, max_length=120)
    dosis: str | None = Field(default=None, max_length=120)
    frecuencia: str | None = Field(default=None, max_length=120)
    via: str | None = Field(default=None, max_length=60)
    duracion_dias: int | None = Field(default=None, ge=1, le=365)
    indicaciones: str | None = Field(default=None, max_length=500)


class Atencion(BaseModel):
    turno_id: UUID | None = None
    fecha: datetime | None = None
    tipo: Literal["consulta", "control", "vacunacion", "estudio", "cirugia", "urgencia", "otro"] = "consulta"
    motivo: str | None = Field(default=None, max_length=500)
    anamnesis: str | None = Field(default=None, max_length=4000)
    examen: str | None = Field(default=None, max_length=4000)
    diagnostico: str | None = Field(default=None, max_length=2000)
    tratamiento: str | None = Field(default=None, max_length=2000)
    indicaciones: str | None = Field(default=None, max_length=2000)
    proximo_control: date | None = None
    peso_kg: float | None = Field(default=None, gt=0, lt=200)
    temperatura: float | None = Field(default=None, ge=30, le=45)
    recetas: list[Receta] = Field(default_factory=list, max_length=15)


class Preventivo(BaseModel):
    tipo: Literal["vacuna", "desparasitacion_interna", "desparasitacion_externa", "otro"]
    producto: str = Field(min_length=2, max_length=120)
    lote: str | None = Field(default=None, max_length=60)
    aplicada_en: date
    proxima_en: date | None = None
    notas: str | None = Field(default=None, max_length=500)


class Condicion(BaseModel):
    tipo: Literal["alergia", "cronica", "otra"]
    descripcion: str = Field(min_length=2, max_length=300)
    activa: bool = True


def _t(v: str | None) -> str | None:
    return v.strip() or None if isinstance(v, str) else v


def _contexto(prestador_id: UUID, mascota_id: UUID, usuario: dict, roles: set[str]) -> tuple[str, str, dict]:
    pid, mid = str(prestador_id), str(mascota_id)
    exigir_rol(usuario, pid, roles)
    return pid, mid, paciente_del_prestador(pid, mid)


@router.get("/historia")
def historia(prestador_id: UUID, mascota_id: UUID, usuario: dict = Depends(usuario_actual)):
    pid, mid, paciente = _contexto(prestador_id, mascota_id, usuario, TODOS_LOS_ROLES)
    sb = sb_servicio()
    atenciones = (
        sb.table("atenciones")
        .select("*, recetas(*), mediciones(tipo, valor, unidad), profesional:usuarios!atenciones_profesional_id_fkey(nombre, email)")
        .eq("prestador_id", pid).eq("mascota_id", mid).order("fecha", desc=True).limit(200).execute().data
    )
    preventivos = (
        sb.table("preventivos").select("*").eq("mascota_id", mid)
        .order("aplicada_en", desc=True).limit(200).execute().data
    )
    mediciones = (
        sb.table("mediciones").select("id, tipo, valor, unidad, medido_en")
        .eq("mascota_id", mid).in_("tipo", ["peso", "temperatura"]).order("medido_en").limit(500).execute().data
    )
    condiciones = sb.table("condiciones").select("*").eq("mascota_id", mid).order("creado_en", desc=True).execute().data
    extra = sb.table("mascotas").select("foto_url, peso_min, peso_max").eq("id", mid).limit(1).execute().data[0]
    foto = extra.get("foto_url")
    adjuntos = con_links(adjuntos_para_negocio(pid, mid))
    for a in adjuntos:
        a.pop("atencion", None)
        a["mio"] = a.pop("subido_por", None) == usuario["id"]
    return {
        **paciente,
        "foto": links_firmados([foto]).get(foto or ""),
        "peso_min": extra.get("peso_min"),
        "peso_max": extra.get("peso_max"),
        "atenciones": atenciones,
        "preventivos": preventivos,
        "mediciones": mediciones,
        "condiciones": condiciones,
        "adjuntos": adjuntos,
    }


@router.post("/atenciones", status_code=201)
def crear_atencion(prestador_id: UUID, mascota_id: UUID, datos: Atencion, usuario: dict = Depends(usuario_actual)):
    pid, mid, _ = _contexto(prestador_id, mascota_id, usuario, CLINICOS)
    sb = sb_servicio()
    turno_id = str(datos.turno_id) if datos.turno_id else None
    ahora = datetime.now(ZONA)
    if turno_id:
        t = sb.table("turnos").select("id, mascota_id, inicio").eq("id", turno_id).eq("prestador_id", pid).limit(1).execute().data
        if not t or t[0]["mascota_id"] != mid:
            raise HTTPException(400, "Ese turno no es de esta mascota")
        inicio = datetime.fromisoformat(t[0]["inicio"]).astimezone(ZONA)
        if inicio > ahora + timedelta(hours=HORAS_ANTES_PARA_ATENDER):
            raise HTTPException(400, f"Ese turno es para el {inicio:%d/%m} a las {inicio:%H:%M}. Lo vas a poder atender ese día")
        if sb.table("atenciones").select("id").eq("turno_id", turno_id).limit(1).execute().data:
            raise HTTPException(409, "Ese turno ya tiene una atención cargada")
    fecha = datos.fecha or ahora
    if fecha.tzinfo is None:
        fecha = fecha.replace(tzinfo=ZONA)
    if fecha > ahora + timedelta(minutes=5):
        raise HTTPException(400, "La fecha de la atención no puede ser futura")
    fila = {
        "prestador_id": pid,
        "mascota_id": mid,
        "turno_id": turno_id,
        "profesional_id": usuario["id"],
        "fecha": fecha.isoformat(),
        "tipo": datos.tipo,
        "proximo_control": datos.proximo_control.isoformat() if datos.proximo_control else None,
        **{k: _t(getattr(datos, k)) for k in ("motivo", "anamnesis", "examen", "diagnostico", "tratamiento", "indicaciones")},
    }
    atencion = sb.table("atenciones").insert(fila).execute().data[0]
    try:
        if datos.recetas:
            sb.table("recetas").insert([
                {**{k: _t(v) for k, v in r.model_dump().items()}, "atencion_id": atencion["id"], "mascota_id": mid}
                for r in datos.recetas
            ]).execute()
    except Exception:
        log.exception("No se pudieron guardar las recetas de la atención %s", atencion["id"])
        sb.table("atenciones").delete().eq("id", atencion["id"]).execute()
        raise HTTPException(500, "No se pudo guardar la receta. No se guardó la atención: probá de nuevo")
    medidas = []
    if datos.peso_kg:
        medidas.append({"tipo": "peso", "valor": datos.peso_kg, "unidad": "kg"})
    if datos.temperatura:
        medidas.append({"tipo": "temperatura", "valor": datos.temperatura, "unidad": "°C"})
    try:
        if medidas:
            sb.table("mediciones").insert([
                {**m, "mascota_id": mid, "atencion_id": atencion["id"], "medido_en": fecha.isoformat(), "registrado_por": usuario["id"]}
                for m in medidas
            ]).execute()
    except Exception:
        log.exception("No se pudieron guardar las mediciones de la atención %s", atencion["id"])
        sb.table("atenciones").delete().eq("id", atencion["id"]).execute()
        raise HTTPException(500, "No se pudo guardar el peso o la temperatura. No se guardó la atención: probá de nuevo")
    if datos.peso_kg and fecha >= ahora - timedelta(days=2):
        revisar_peso(mid, datos.peso_kg)
    if turno_id:
        sb.table("turnos").update({"estado": "atendido"}).eq("id", turno_id).execute()
        sb.table("notificaciones").update({"estado": "cancelada"}).eq("estado", "pendiente").eq("datos->>turno_id", turno_id).execute()
        pedir_resena(turno_id, mid, pid)
    return atencion


@router.put("/atenciones/{atencion_id}")
def editar_atencion(prestador_id: UUID, mascota_id: UUID, atencion_id: UUID, datos: Atencion, usuario: dict = Depends(usuario_actual)):
    pid, mid, _ = _contexto(prestador_id, mascota_id, usuario, CLINICOS)
    sb = sb_servicio()
    actual = sb.table("atenciones").select("id, profesional_id, creado_en").eq("id", str(atencion_id)).eq("prestador_id", pid).eq("mascota_id", mid).limit(1).execute().data
    if not actual:
        raise HTTPException(404, "No existe esa atención")
    rol = exigir_rol(usuario, pid, CLINICOS)
    if actual[0]["profesional_id"] != usuario["id"] and rol not in ("titular", "admin"):
        raise HTTPException(403, "Solo quien la cargó o el titular pueden editarla")
    if datetime.fromisoformat(actual[0]["creado_en"]) < datetime.now(timezone.utc) - timedelta(days=7):
        raise HTTPException(400, "Pasaron más de 7 días: agregá una nueva atención en lugar de editar esta")
    sb.table("atenciones").update({
        "tipo": datos.tipo,
        "proximo_control": datos.proximo_control.isoformat() if datos.proximo_control else None,
        **{k: _t(getattr(datos, k)) for k in ("motivo", "anamnesis", "examen", "diagnostico", "tratamiento", "indicaciones")},
    }).eq("id", str(atencion_id)).execute()
    sb.table("recetas").delete().eq("atencion_id", str(atencion_id)).execute()
    if datos.recetas:
        sb.table("recetas").insert([
            {**{k: _t(v) for k, v in r.model_dump().items()}, "atencion_id": str(atencion_id), "mascota_id": mid}
            for r in datos.recetas
        ]).execute()
    return {"ok": True}


@router.post("/preventivos", status_code=201)
def crear_preventivo(prestador_id: UUID, mascota_id: UUID, datos: Preventivo, usuario: dict = Depends(usuario_actual)):
    pid, mid, paciente = _contexto(prestador_id, mascota_id, usuario, CLINICOS)
    if datos.proxima_en and datos.proxima_en < datos.aplicada_en:
        raise HTTPException(400, "La próxima dosis no puede ser antes de la aplicación")
    if datos.aplicada_en > datetime.now(ZONA).date():
        raise HTTPException(400, "La fecha de aplicación no puede ser futura")
    fila = (
        sb_servicio().table("preventivos").insert({
            "mascota_id": mid,
            "prestador_id": pid,
            "tipo": datos.tipo,
            "producto": datos.producto.strip(),
            "lote": _t(datos.lote),
            "aplicada_en": datos.aplicada_en.isoformat(),
            "proxima_en": datos.proxima_en.isoformat() if datos.proxima_en else None,
            "aplicada_por": usuario["id"],
            "notas": _t(datos.notas),
        }).execute().data[0]
    )
    if datos.proxima_en:
        cuando = datetime.combine(datos.proxima_en - timedelta(days=7), time(10, 0), ZONA)
        if cuando < datetime.now(ZONA):
            cuando = datetime.combine(datos.proxima_en - timedelta(days=1), time(10, 0), ZONA)
        if cuando > datetime.now(ZONA):
            nombre = sb_servicio().table("prestadores").select("nombre").eq("id", pid).limit(1).execute().data[0]["nombre"]
            encolar_preventivo(fila, paciente["mascota"]["nombre"], nombre, cuando)
    return fila


@router.post("/condiciones", status_code=201)
def crear_condicion(prestador_id: UUID, mascota_id: UUID, datos: Condicion, usuario: dict = Depends(usuario_actual)):
    pid, mid, _ = _contexto(prestador_id, mascota_id, usuario, CLINICOS)
    return sb_servicio().table("condiciones").insert({
        "mascota_id": mid,
        "prestador_id": pid,
        "tipo": datos.tipo,
        "descripcion": datos.descripcion.strip(),
        "activa": datos.activa,
        "registrada_por": usuario["id"],
    }).execute().data[0]


@router.put("/condiciones/{condicion_id}")
def editar_condicion(prestador_id: UUID, mascota_id: UUID, condicion_id: UUID, datos: Condicion, usuario: dict = Depends(usuario_actual)):
    pid, mid, _ = _contexto(prestador_id, mascota_id, usuario, CLINICOS)
    res = (
        sb_servicio().table("condiciones")
        .update({"tipo": datos.tipo, "descripcion": datos.descripcion.strip(), "activa": datos.activa})
        .eq("id", str(condicion_id)).eq("mascota_id", mid).execute().data
    )
    if not res:
        raise HTTPException(404, "No existe esa condición")
    return res[0]



@router.put("/rango-peso")
def rango_peso(prestador_id: UUID, mascota_id: UUID, datos: RangoPeso, usuario: dict = Depends(usuario_actual)):
    _, mid, _ = _contexto(prestador_id, mascota_id, usuario, CLINICOS)
    fila = guardar_rango(mid, datos)
    return {"peso_min": fila.get("peso_min"), "peso_max": fila.get("peso_max")}
