import hashlib
import secrets
from datetime import date, datetime, time, timedelta, timezone
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from archivos import con_foto, con_links
from avisos import ZONA, avisar_negocio_cancelacion, cancelar_pendientes_de_turno, encolar_preventivo
from config import config
from deps import TODOS_LOS_ROLES, Limitador, exigir_rol, usuario_actual
from routers.archivos import adjuntos_para_tutor
from routers.pacientes import CAMPOS_MASCOTA, DatosMascota, _limpio, paciente_del_prestador
from supabase_cliente import sb_servicio

router = APIRouter(tags=["mis mascotas"])

limitar_altas = Limitador(20, 3600, "Cargaste muchas mascotas seguidas. Probá más tarde")
limitar_vinculos = Limitador(30, 600, "Demasiados intentos con invitaciones. Esperá unos minutos")

VIGENCIA_INVITACION = timedelta(days=14)
HORAS_MINIMAS_PARA_CANCELAR = 2


class Peso(BaseModel):
    peso_kg: float = Field(gt=0, lt=200)
    medido_en: date | None = None


class PreventivoTutor(BaseModel):
    tipo: Literal["vacuna", "desparasitacion_interna", "desparasitacion_externa", "otro"]
    producto: str = Field(min_length=2, max_length=120)
    aplicada_en: date
    proxima_en: date | None = None
    notas: str | None = Field(default=None, max_length=500)


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _mi_vinculo(usuario_id: str, mascota_id: str) -> dict:
    res = (
        sb_servicio().table("mascota_tutores").select("rol")
        .eq("mascota_id", mascota_id).eq("usuario_id", usuario_id).eq("estado", "activo").limit(1).execute().data
    )
    if not res:
        raise HTTPException(404, "No encontramos esa mascota entre las tuyas")
    return res[0]


def _ahora() -> datetime:
    return datetime.now(ZONA)


@router.post("/mis-mascotas", status_code=201, dependencies=[Depends(limitar_altas)])
def crear(datos: DatosMascota, usuario: dict = Depends(usuario_actual)):
    sb = sb_servicio()
    mascota = _limpio(datos)
    if mascota.get("microchip"):
        if sb.table("mascotas").select("id").eq("microchip", mascota["microchip"]).limit(1).execute().data:
            raise HTTPException(409, "Ese microchip ya está registrado en Vete. Si es tu mascota, pedile a la veterinaria que te invite")
    nueva = sb.table("mascotas").insert({**mascota, "creado_por": usuario["id"]}).execute().data[0]
    try:
        sb.table("mascota_tutores").insert({
            "mascota_id": nueva["id"], "usuario_id": usuario["id"], "rol": "titular", "estado": "activo",
        }).execute()
    except Exception:
        sb.table("mascotas").delete().eq("id", nueva["id"]).execute()
        raise
    return nueva


@router.get("/mis-mascotas/{mascota_id}")
def ficha(mascota_id: UUID, usuario: dict = Depends(usuario_actual)):
    mid = str(mascota_id)
    vinculo = _mi_vinculo(usuario["id"], mid)
    sb = sb_servicio()
    mascota = con_foto(sb.table("mascotas").select(f"{CAMPOS_MASCOTA}, foto_url").eq("id", mid).limit(1).execute().data)[0]
    adjuntos = con_links(adjuntos_para_tutor(mid))
    for a in adjuntos:
        a["mio"] = a.pop("subido_por", None) == usuario["id"]
    atenciones = (
        sb.table("atenciones")
        .select("id, fecha, tipo, motivo, diagnostico, tratamiento, indicaciones, proximo_control, "
                "negocio:prestadores(id, nombre), profesional:usuarios!atenciones_profesional_id_fkey(nombre), "
                "recetas(medicamento, presentacion, dosis, frecuencia, via, duracion_dias, indicaciones), mediciones(tipo, valor, unidad)")
        .eq("mascota_id", mid).order("fecha", desc=True).limit(200).execute().data
    )
    preventivos = (
        sb.table("preventivos")
        .select("id, tipo, producto, aplicada_en, proxima_en, notas, prestador_id, aplicada_por, negocio:prestadores(nombre)")
        .eq("mascota_id", mid).order("aplicada_en", desc=True).limit(200).execute().data
    )
    for p in preventivos:
        p["cargada_por_tutor"] = p.pop("prestador_id") is None
        p.pop("aplicada_por", None)
    mediciones = (
        sb.table("mediciones").select("id, tipo, valor, unidad, medido_en")
        .eq("mascota_id", mid).eq("tipo", "peso").order("medido_en").limit(500).execute().data
    )
    condiciones = (
        sb.table("condiciones").select("id, tipo, descripcion, activa")
        .eq("mascota_id", mid).eq("activa", True).order("creado_en", desc=True).execute().data
    )
    desde = (_ahora() - timedelta(days=180)).isoformat()
    turnos = (
        sb.table("turnos")
        .select("id, inicio, fin, estado, motivo, negocio:prestadores(id, nombre, direccion), servicio:servicios(nombre)")
        .eq("mascota_id", mid).gte("inicio", desde).order("inicio", desc=True).limit(50).execute().data
    )
    return {
        "mascota": mascota,
        "mi_rol": vinculo["rol"],
        "atenciones": atenciones,
        "preventivos": preventivos,
        "mediciones": mediciones,
        "condiciones": condiciones,
        "turnos": turnos,
        "adjuntos": adjuntos,
    }


@router.put("/mis-mascotas/{mascota_id}")
def editar(mascota_id: UUID, datos: DatosMascota, usuario: dict = Depends(usuario_actual)):
    mid = str(mascota_id)
    if _mi_vinculo(usuario["id"], mid)["rol"] != "titular":
        raise HTTPException(403, "Solo el titular puede cambiar los datos")
    sb = sb_servicio()
    mascota = _limpio(datos)
    if mascota.get("microchip"):
        if sb.table("mascotas").select("id").eq("microchip", mascota["microchip"]).neq("id", mid).limit(1).execute().data:
            raise HTTPException(409, "Ese microchip ya está registrado en otra mascota")
    return sb.table("mascotas").update(mascota).eq("id", mid).execute().data[0]


@router.post("/mis-mascotas/{mascota_id}/peso", status_code=201)
def cargar_peso(mascota_id: UUID, datos: Peso, usuario: dict = Depends(usuario_actual)):
    mid = str(mascota_id)
    _mi_vinculo(usuario["id"], mid)
    dia = datos.medido_en or _ahora().date()
    if dia > _ahora().date():
        raise HTTPException(400, "La fecha no puede ser futura")
    return sb_servicio().table("mediciones").insert({
        "mascota_id": mid,
        "tipo": "peso",
        "valor": datos.peso_kg,
        "unidad": "kg",
        "medido_en": datetime.combine(dia, time(12, 0), ZONA).isoformat(),
        "registrado_por": usuario["id"],
    }).execute().data[0]


@router.post("/mis-mascotas/{mascota_id}/preventivos", status_code=201)
def cargar_preventivo(mascota_id: UUID, datos: PreventivoTutor, usuario: dict = Depends(usuario_actual)):
    mid = str(mascota_id)
    _mi_vinculo(usuario["id"], mid)
    hoy = _ahora().date()
    if datos.aplicada_en > hoy:
        raise HTTPException(400, "La fecha de aplicación no puede ser futura")
    if datos.proxima_en and datos.proxima_en < datos.aplicada_en:
        raise HTTPException(400, "La próxima dosis no puede ser antes de la aplicación")
    sb = sb_servicio()
    fila = sb.table("preventivos").insert({
        "mascota_id": mid,
        "prestador_id": None,
        "tipo": datos.tipo,
        "producto": datos.producto.strip(),
        "aplicada_en": datos.aplicada_en.isoformat(),
        "proxima_en": datos.proxima_en.isoformat() if datos.proxima_en else None,
        "aplicada_por": usuario["id"],
        "notas": (datos.notas or "").strip() or None,
    }).execute().data[0]
    if datos.proxima_en:
        cuando = datetime.combine(datos.proxima_en - timedelta(days=7), time(10, 0), ZONA)
        if cuando < _ahora():
            cuando = datetime.combine(datos.proxima_en - timedelta(days=1), time(10, 0), ZONA)
        if cuando > _ahora():
            nombre = sb.table("mascotas").select("nombre").eq("id", mid).limit(1).execute().data[0]["nombre"]
            encolar_preventivo(fila, nombre, "tu veterinaria", cuando)
    return fila


@router.delete("/mis-mascotas/{mascota_id}/preventivos/{preventivo_id}")
def borrar_preventivo(mascota_id: UUID, preventivo_id: UUID, usuario: dict = Depends(usuario_actual)):
    mid, prid = str(mascota_id), str(preventivo_id)
    _mi_vinculo(usuario["id"], mid)
    sb = sb_servicio()
    res = (
        sb.table("preventivos").select("id").eq("id", prid).eq("mascota_id", mid)
        .is_("prestador_id", "null").eq("aplicada_por", usuario["id"]).limit(1).execute().data
    )
    if not res:
        raise HTTPException(403, "Solo podés borrar lo que cargaste vos")
    sb.table("notificaciones").update({"estado": "cancelada"}).eq("estado", "pendiente").eq("datos->>preventivo_id", prid).execute()
    sb.table("preventivos").delete().eq("id", prid).execute()
    return {"ok": True}


@router.get("/mis-turnos")
def mis_turnos(usuario: dict = Depends(usuario_actual)):
    sb = sb_servicio()
    ids = [
        f["mascota_id"] for f in
        sb.table("mascota_tutores").select("mascota_id").eq("usuario_id", usuario["id"]).eq("estado", "activo").execute().data
    ]
    if not ids:
        return []
    return (
        sb.table("turnos")
        .select("id, inicio, fin, estado, motivo, mascota:mascotas(id, nombre, especie), "
                "negocio:prestadores(id, nombre, direccion), servicio:servicios(nombre)")
        .in_("mascota_id", ids).in_("estado", ["pedido", "confirmado"])
        .gte("inicio", _ahora().isoformat()).order("inicio").limit(50).execute().data
    )


@router.post("/mis-turnos/{turno_id}/cancelar")
def cancelar_turno(turno_id: UUID, usuario: dict = Depends(usuario_actual)):
    tid = str(turno_id)
    sb = sb_servicio()
    res = sb.table("turnos").select("*, mascota:mascotas(nombre)").eq("id", tid).limit(1).execute().data
    if not res:
        raise HTTPException(404, "No existe ese turno")
    turno = res[0]
    _mi_vinculo(usuario["id"], turno["mascota_id"])
    if turno["estado"] not in ("pedido", "confirmado"):
        raise HTTPException(400, "Ese turno ya no se puede cancelar")
    if datetime.fromisoformat(turno["inicio"]) < _ahora() + timedelta(hours=HORAS_MINIMAS_PARA_CANCELAR):
        raise HTTPException(400, f"Falta menos de {HORAS_MINIMAS_PARA_CANCELAR} horas: avisale directamente al negocio")
    sb.table("turnos").update({"estado": "cancelado"}).eq("id", tid).execute()
    cancelar_pendientes_de_turno(tid)
    avisar_negocio_cancelacion(
        turno, (turno.get("mascota") or {}).get("nombre", "una mascota"),
        usuario.get("nombre") or usuario.get("email") or "El tutor",
    )
    return {"ok": True}


@router.post("/prestadores/{prestador_id}/pacientes/{mascota_id}/invitar-tutor")
def invitar_tutor(prestador_id: UUID, mascota_id: UUID, usuario: dict = Depends(usuario_actual)):
    pid, mid = str(prestador_id), str(mascota_id)
    exigir_rol(usuario, pid, TODOS_LOS_ROLES)
    paciente = paciente_del_prestador(pid, mid)
    if paciente["tutor"]["tiene_cuenta"]:
        raise HTTPException(409, "El tutor ya tiene la mascota en su cuenta de Vete")
    sb = sb_servicio()
    token = secrets.token_urlsafe(32)
    res = (
        sb.table("mascota_tutores").update({"token_invitacion": _hash(token), "invitado_por": usuario["id"]})
        .eq("mascota_id", mid).eq("rol", "titular").neq("estado", "revocado").is_("usuario_id", "null").execute().data
    )
    if not res:
        raise HTTPException(404, "Esta mascota no tiene tutor cargado")
    link = f"{config().frontend_url}/vincular/{token}"
    negocio = sb.table("prestadores").select("nombre").eq("id", pid).limit(1).execute().data[0]["nombre"]
    nombre_mascota = paciente["mascota"]["nombre"]
    email = paciente["tutor"]["email"]
    if email:
        sb.table("notificaciones").insert({
            "email": email,
            "canal": "email",
            "tipo": "invitacion_tutor",
            "asunto": f"{negocio} te invita a ver la libreta de {nombre_mascota}",
            "cuerpo": f"{negocio} cargó a {nombre_mascota} en Vete. Entrá con este link para tener sus vacunas, "
                      f"su peso y su historia en tu celular: {link}",
            "datos": {"nombre": paciente["tutor"]["nombre"], "mascota": nombre_mascota, "negocio": negocio, "link": link},
        }).execute()
    return {
        "link": link,
        "email_enviado": bool(email),
        "mensaje": f"Hola! Te invitamos a ver la libreta de {nombre_mascota} en Vete: {link}",
        "vence_en": (datetime.now(timezone.utc) + VIGENCIA_INVITACION).isoformat(),
    }


def _vinculo_por_token(token: str) -> dict:
    if not 20 <= len(token) <= 100:
        raise HTTPException(404, "El link no es válido")
    res = (
        sb_servicio().table("mascota_tutores")
        .select("id, mascota_id, usuario_id, actualizado_en, mascota:mascotas(nombre, especie)")
        .eq("token_invitacion", _hash(token)).neq("estado", "revocado").limit(1).execute().data
    )
    if not res or res[0].get("usuario_id"):
        raise HTTPException(404, "El link no es válido o ya se usó")
    if datetime.fromisoformat(res[0]["actualizado_en"]) < datetime.now(timezone.utc) - VIGENCIA_INVITACION:
        raise HTTPException(410, "El link venció. Pedile a la veterinaria uno nuevo")
    return res[0]


def _negocios_de(mascota_id: str) -> list[str]:
    filas = (
        sb_servicio().table("pacientes").select("negocio:prestadores(nombre)")
        .eq("mascota_id", mascota_id).execute().data
    )
    return [f["negocio"]["nombre"] for f in filas if f.get("negocio")]


@router.get("/vincular/{token}", dependencies=[Depends(limitar_vinculos)])
def ver_vinculo(token: str):
    v = _vinculo_por_token(token)
    return {"mascota": v["mascota"], "negocios": _negocios_de(v["mascota_id"])}


@router.post("/vincular/{token}", dependencies=[Depends(limitar_vinculos)])
def aceptar_vinculo(token: str, usuario: dict = Depends(usuario_actual)):
    v = _vinculo_por_token(token)
    sb = sb_servicio()
    ya = (
        sb.table("mascota_tutores").select("id").eq("mascota_id", v["mascota_id"])
        .eq("usuario_id", usuario["id"]).limit(1).execute().data
    )
    if ya:
        raise HTTPException(409, "Esta mascota ya está en tu cuenta")
    sb.table("mascota_tutores").update({
        "usuario_id": usuario["id"], "estado": "activo", "token_invitacion": None,
    }).eq("id", v["id"]).is_("usuario_id", "null").execute()
    return {"mascota_id": v["mascota_id"]}
