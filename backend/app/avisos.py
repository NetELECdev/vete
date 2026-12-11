from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from config import config
from supabase_cliente import sb_servicio

ZONA = ZoneInfo("America/Argentina/Buenos_Aires")


DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def _partes_fecha(inicio_iso: str) -> tuple[str, str]:
    d = datetime.fromisoformat(inicio_iso).astimezone(ZONA)
    return f"{DIAS[d.weekday()]} {d:%d/%m}", f"{d:%H:%M}"


def _fecha_texto(inicio_iso: str) -> str:
    fecha, hora = _partes_fecha(inicio_iso)
    return f"{fecha} a las {hora}"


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
        "datos": {
            "turno_id": turno["id"],
            "prestador_id": turno["prestador_id"],
            "nombre": tutor["nombre"],
            "mascota": mascota,
            "negocio": negocio,
            "fecha": _partes_fecha(turno["inicio"])[0],
            "hora": _partes_fecha(turno["inicio"])[1],
        },
        "programada_para": (programada_para or datetime.now(timezone.utc)).isoformat(),
    }
    filas = []
    if tutor["email"]:
        filas.append({**base, "canal": "email", "email": tutor["email"]})
    if tutor["telefono"] and tutor["whatsapp_acepta"] and config().whatsapp_activo:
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


def _avisar_titulares(turno: dict, tipo: str, asunto: str, cuerpo: str, mascota: str) -> None:
    sb = sb_servicio()
    miembros = (
        sb.table("prestador_miembros")
        .select("usuario:usuarios(id, nombre, email, telefono, whatsapp_acepta)")
        .eq("prestador_id", turno["prestador_id"]).eq("activo", True).eq("rol", "titular").execute().data
    )
    fecha, hora = _partes_fecha(turno["inicio"])
    filas = []
    for m in miembros:
        u = m.get("usuario") or {}
        base = {
            "usuario_id": u.get("id"),
            "tipo": tipo,
            "asunto": asunto,
            "cuerpo": cuerpo,
            "datos": {
                "turno_id": turno["id"],
                "prestador_id": turno["prestador_id"],
                "nombre": u.get("nombre"),
                "mascota": mascota,
                "negocio": "Vete",
                "fecha": fecha,
                "hora": hora,
            },
        }
        if u.get("email"):
            filas.append({**base, "canal": "email", "email": u["email"]})
        if u.get("telefono") and u.get("whatsapp_acepta") and config().whatsapp_activo:
            filas.append({**base, "canal": "whatsapp", "telefono": u["telefono"]})
    if filas:
        sb.table("notificaciones").insert(filas).execute()


def avisar_negocio_turno_online(turno: dict, mascota: str, tutor: str) -> None:
    cuando = _fecha_texto(turno["inicio"])
    _avisar_titulares(
        turno, "turno_online_negocio", f"Nuevo turno online: {mascota}",
        f"{tutor} reservó un turno para {mascota} el {cuando}. Lo ves en la agenda de Vete.", mascota,
    )


def avisar_negocio_cancelacion(turno: dict, mascota: str, tutor: str) -> None:
    cuando = _fecha_texto(turno["inicio"])
    _avisar_titulares(
        turno, "turno_cancelado_negocio", f"Turno cancelado: {mascota}",
        f"{tutor} canceló el turno de {mascota} del {cuando}. Ese horario quedó libre en la agenda.", mascota,
    )


TIPOS_PREVENTIVO = {
    "vacuna": "la vacuna",
    "desparasitacion_interna": "la desparasitación interna",
    "desparasitacion_externa": "la desparasitación externa",
    "otro": "el próximo cuidado",
}


def encolar_preventivo(preventivo: dict, mascota: str, negocio: str, cuando: datetime) -> int:
    tutor = _tutor(preventivo["mascota_id"])
    if not tutor:
        return 0
    proxima = datetime.fromisoformat(preventivo["proxima_en"]).date()
    fecha = f"{DIAS[proxima.weekday()]} {proxima:%d/%m}"
    que = TIPOS_PREVENTIVO.get(preventivo["tipo"], "el próximo cuidado")
    base = {
        "usuario_id": tutor["usuario_id"],
        "tipo": "preventivo_proximo",
        "asunto": f"Se acerca {que} de {mascota}",
        "cuerpo": f"A {mascota} le toca {que} ({preventivo['producto']}) el {fecha}. Pedí turno en {negocio}.",
        "datos": {
            "preventivo_id": preventivo["id"],
            "prestador_id": preventivo["prestador_id"],
            "nombre": tutor["nombre"],
            "mascota": mascota,
            "negocio": negocio,
            "fecha": fecha,
            "hora": "",
        },
        "programada_para": cuando.isoformat(),
    }
    filas = []
    if tutor["email"]:
        filas.append({**base, "canal": "email", "email": tutor["email"]})
    if tutor["telefono"] and tutor["whatsapp_acepta"] and config().whatsapp_activo:
        filas.append({**base, "canal": "whatsapp", "telefono": tutor["telefono"]})
    if filas:
        sb_servicio().table("notificaciones").insert(filas).execute()
    return len(filas)


def revisar_peso(mascota_id: str, peso: float) -> int:
    sb = sb_servicio()
    m = sb.table("mascotas").select("nombre, peso_min, peso_max").eq("id", mascota_id).limit(1).execute().data
    if not m:
        return 0
    m = m[0]
    minimo = float(m["peso_min"]) if m.get("peso_min") is not None else None
    maximo = float(m["peso_max"]) if m.get("peso_max") is not None else None
    if (minimo is None or peso >= minimo) and (maximo is None or peso <= maximo):
        return 0
    rango = " y ".join(x for x in (
        f"mínimo {minimo:g} kg" if minimo is not None else "",
        f"máximo {maximo:g} kg" if maximo is not None else "",
    ) if x)
    estado = "bajo" if minimo is not None and peso < minimo else "alto"
    tutores = (
        sb.table("mascota_tutores").select("usuario:usuarios!mascota_tutores_usuario_id_fkey(id, nombre, email)")
        .eq("mascota_id", mascota_id).eq("estado", "activo").execute().data
    )
    filas = []
    for t in tutores:
        u = t.get("usuario") or {}
        if not u.get("email"):
            continue
        filas.append({
            "usuario_id": u["id"],
            "email": u["email"],
            "canal": "email",
            "tipo": "peso_fuera_de_rango",
            "asunto": f"El peso de {m['nombre']} está {estado}",
            "cuerpo": f"Se registró un peso de {peso:g} kg para {m['nombre']}, fuera del rango esperado ({rango}). "
                      "Si el cambio fue brusco o lo ves decaído, consultá con la veterinaria.",
            "datos": {"nombre": u.get("nombre"), "mascota": m["nombre"], "mascota_id": mascota_id,
                      "link": f"{config().frontend_url}/mascota/{mascota_id}?ver=peso"},
        })
    if filas:
        sb.table("notificaciones").insert(filas).execute()
    return len(filas)


def pedir_resena(turno_id: str, mascota_id: str, prestador_id: str) -> int:
    tutor = _tutor(mascota_id)
    if not tutor or not tutor.get("usuario_id") or not tutor.get("email"):
        return 0
    sb = sb_servicio()
    p = sb.table("prestadores").select("nombre").eq("id", prestador_id).limit(1).execute().data
    m = sb.table("mascotas").select("nombre").eq("id", mascota_id).limit(1).execute().data
    negocio = p[0]["nombre"] if p else "la veterinaria"
    mascota = m[0]["nombre"] if m else "tu mascota"
    sb.table("notificaciones").insert({
        "usuario_id": tutor["usuario_id"],
        "email": tutor["email"],
        "canal": "email",
        "tipo": "pedir_resena",
        "asunto": f"¿Cómo les fue en {negocio}?",
        "cuerpo": f"Contanos cómo fue la atención de {mascota} en {negocio}. Tu opinión ayuda a otros tutores a elegir.",
        "datos": {"turno_id": turno_id, "nombre": tutor["nombre"], "mascota": mascota, "negocio": negocio,
                  "link": f"{config().frontend_url}/mascota/{mascota_id}?ver=turnos"},
        "programada_para": (datetime.now(timezone.utc) + timedelta(hours=3)).isoformat(),
    }).execute()
    return 1


def avisar_miembros(prestador_id: str, roles: list[str], tipo: str, asunto: str, cuerpo: str, datos: dict) -> int:
    sb = sb_servicio()
    miembros = (
        sb.table("prestador_miembros").select("usuario:usuarios(id, nombre, email)")
        .eq("prestador_id", prestador_id).eq("activo", True).in_("rol", roles).execute().data
    )
    filas = [
        {
            "usuario_id": u["id"], "email": u["email"], "canal": "email", "tipo": tipo,
            "asunto": asunto, "cuerpo": cuerpo, "datos": {**datos, "nombre": u.get("nombre")},
        }
        for m in miembros if (u := m.get("usuario") or {}).get("email")
    ]
    if filas:
        sb.table("notificaciones").insert(filas).execute()
    return len(filas)


def avisar_usuario(usuario_id: str, tipo: str, asunto: str, cuerpo: str, datos: dict) -> int:
    sb = sb_servicio()
    u = sb.table("usuarios").select("id, nombre, email").eq("id", usuario_id).limit(1).execute().data
    if not u or not u[0].get("email"):
        return 0
    sb.table("notificaciones").insert({
        "usuario_id": usuario_id, "email": u[0]["email"], "canal": "email", "tipo": tipo,
        "asunto": asunto, "cuerpo": cuerpo, "datos": {**datos, "nombre": u[0].get("nombre")},
    }).execute()
    return 1
