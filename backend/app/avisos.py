from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from supabase_cliente import sb_servicio

ZONA = ZoneInfo("America/Argentina/Buenos_Aires")


def _fecha_texto(inicio_iso: str) -> str:
    d = datetime.fromisoformat(inicio_iso).astimezone(ZONA)
    dias = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
    return f"{dias[d.weekday()]} {d:%d/%m} a las {d:%H:%M}"


def _tutor(mascota_id: str) -> dict | None:
    res = (
        sb_servicio().table("mascota_tutores")
        .select("usuario_id, nombre_contacto, email_contacto, telefono_contacto, whatsapp_acepta, usuario:usuarios!mascota_tutores_usuario_id_fkey(nombre, email, telefono, whatsapp_acepta)")
        .eq("mascota_id", mascota_id).eq("rol", "titular").neq("estado", "revocado").limit(1).execute().data
    )
    if not res:
        return None
    t = res[0]
    u = t.get("usuario") or {}
    return {
        "usuario_id": t.get("usuario_id"),
        "nombre": u.get("nombre") or t.get("nombre_contacto"),
        "email": u.get("email") or t.get("email_contacto"),
        "telefono": u.get("telefono") or t.get("telefono_contacto"),
        "whatsapp_acepta": bool(u.get("whatsapp_acepta") if u else t.get("whatsapp_acepta")),
    }


def encolar_turno(tipo: str, turno: dict, mascota: str, negocio: str, programada_para: datetime | None = None) -> int:
    tutor = _tutor(turno["mascota_id"])
    if not tutor:
        return 0
    cuando = _fecha_texto(turno["inicio"])
    textos = {
        "turno_confirmado": (f"Turno confirmado para {mascota}", f"{negocio}: turno para {mascota} el {cuando}."),
        "turno_recordatorio": (f"Recordatorio: turno de {mascota}", f"Te recordamos el turno de {mascota} en {negocio} el {cuando}."),
        "turno_cancelado": (f"Turno cancelado de {mascota}", f"{negocio} canceló el turno de {mascota} del {cuando}."),
        "turno_reprogramado": (f"Turno reprogramado de {mascota}", f"{negocio} cambió el turno de {mascota} para el {cuando}."),
    }
    asunto, cuerpo = textos[tipo]
    base = {
        "usuario_id": tutor["usuario_id"],
        "tipo": tipo,
        "asunto": asunto,
        "cuerpo": cuerpo,
        "datos": {"turno_id": turno["id"], "prestador_id": turno["prestador_id"], "nombre": tutor["nombre"]},
        "programada_para": (programada_para or datetime.now(timezone.utc)).isoformat(),
    }
    filas = []
    if tutor["email"]:
        filas.append({**base, "canal": "email", "email": tutor["email"]})
    if tutor["telefono"] and tutor["whatsapp_acepta"]:
        filas.append({**base, "canal": "whatsapp", "telefono": tutor["telefono"]})
    if filas:
        sb_servicio().table("notificaciones").insert(filas).execute()
    return len(filas)


def cancelar_pendientes_de_turno(turno_id: str) -> None:
    sb_servicio().table("notificaciones").update({"estado": "cancelada"}).eq("estado", "pendiente").eq(
        "datos->>turno_id", turno_id
    ).execute()


def programar_recordatorio(turno: dict, mascota: str, negocio: str) -> None:
    recordar = datetime.fromisoformat(turno["inicio"]) - timedelta(hours=24)
    if recordar > datetime.now(timezone.utc) + timedelta(minutes=30):
        encolar_turno("turno_recordatorio", turno, mascota, negocio, recordar)


def avisos_de_turno_nuevo(turno: dict, mascota: str, negocio: str) -> None:
    encolar_turno("turno_confirmado", turno, mascota, negocio)
    programar_recordatorio(turno, mascota, negocio)


def avisar_negocio_turno_online(turno: dict, mascota: str, tutor: str) -> None:
    sb = sb_servicio()
    miembros = (
        sb.table("prestador_miembros")
        .select("usuario:usuarios(id, nombre, email, telefono, whatsapp_acepta)")
        .eq("prestador_id", turno["prestador_id"]).eq("activo", True).eq("rol", "titular").execute().data
    )
    cuando = _fecha_texto(turno["inicio"])
    filas = []
    for m in miembros:
        u = m.get("usuario") or {}
        base = {
            "usuario_id": u.get("id"),
            "tipo": "turno_online_negocio",
            "asunto": f"Nuevo turno online: {mascota}",
            "cuerpo": f"{tutor} reservó un turno para {mascota} el {cuando}. Lo ves en la agenda de Vete.",
            "datos": {"turno_id": turno["id"], "prestador_id": turno["prestador_id"], "nombre": u.get("nombre")},
        }
        if u.get("email"):
            filas.append({**base, "canal": "email", "email": u["email"]})
        if u.get("telefono") and u.get("whatsapp_acepta"):
            filas.append({**base, "canal": "whatsapp", "telefono": u["telefono"]})
    if filas:
        sb.table("notificaciones").insert(filas).execute()
