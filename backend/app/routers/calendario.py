import hashlib
import secrets
from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response

from avisos import ZONA
from config import config
from deps import Limitador, usuario_actual
from supabase_cliente import sb_servicio

router = APIRouter(tags=["calendario"])

limitar_calendario = Limitador(30, 600, "Demasiadas consultas al calendario")
TZID = "America/Argentina/Buenos_Aires"
NOMBRES_PREV = {
    "vacuna": "Vacuna",
    "desparasitacion_interna": "Desparasitación interna",
    "desparasitacion_externa": "Desparasitación externa",
    "otro": "Preventivo",
}


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _url(token: str) -> str:
    return f"{config().api_publica.rstrip('/')}/calendario/{token}.ics"


@router.get("/mi-calendario")
def estado(usuario: dict = Depends(usuario_actual)):
    return {"activo": bool(usuario.get("calendario_token"))}


@router.post("/mi-calendario")
def generar(usuario: dict = Depends(usuario_actual)):
    token = secrets.token_urlsafe(32)
    sb_servicio().table("usuarios").update({"calendario_token": _hash(token)}).eq("id", usuario["id"]).execute()
    url = _url(token)
    return {"url": url, "webcal": "webcal://" + url.split("://", 1)[1]}


@router.delete("/mi-calendario")
def apagar(usuario: dict = Depends(usuario_actual)):
    sb_servicio().table("usuarios").update({"calendario_token": None}).eq("id", usuario["id"]).execute()
    return {"ok": True}


def _esc(t: str) -> str:
    barra = chr(92)
    t = t.replace(barra, barra * 2).replace(";", barra + ";").replace(",", barra + ",")
    return t.replace("\r", "").replace("\n", barra + "n")


def _plegar(linea: str) -> list[str]:
    datos = linea.encode()
    if len(datos) <= 75:
        return [linea]
    partes, actual, limite = [], b"", 75
    for ch in linea:
        b = ch.encode()
        if len(actual) + len(b) > limite:
            partes.append(actual.decode())
            actual, limite = b"", 74
        actual += b
    partes.append(actual.decode())
    return [partes[0]] + [" " + p for p in partes[1:]]


def _utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def armar_ics(turnos: list[dict], preventivos: list[dict], cuidados: list[dict], ahora: datetime) -> str:
    sello = _utc(ahora)
    lineas = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Vete//Calendario//ES",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:Vete",
        f"X-WR-TIMEZONE:{TZID}",
        "REFRESH-INTERVAL;VALUE=DURATION:PT6H",
        "X-PUBLISHED-TTL:PT6H",
        "BEGIN:VTIMEZONE",
        f"TZID:{TZID}",
        "BEGIN:STANDARD",
        "DTSTART:19700101T000000",
        "TZOFFSETFROM:-0300",
        "TZOFFSETTO:-0300",
        "TZNAME:-03",
        "END:STANDARD",
        "END:VTIMEZONE",
    ]

    def evento(campos: list[str], alarma: str | None = None):
        lineas.append("BEGIN:VEVENT")
        lineas.append(f"DTSTAMP:{sello}")
        lineas.extend(campos)
        if alarma:
            lineas.extend(["BEGIN:VALARM", "ACTION:DISPLAY", "DESCRIPTION:Recordatorio de Vete", f"TRIGGER:{alarma}", "END:VALARM"])
        lineas.append("END:VEVENT")

    for t in turnos:
        negocio = t.get("negocio") or {}
        mascota = (t.get("mascota") or {}).get("nombre", "")
        servicio = (t.get("servicio") or {}).get("nombre") or "Turno"
        campos = [
            f"UID:turno-{t['id']}@vete",
            f"DTSTART:{_utc(datetime.fromisoformat(t['inicio']))}",
            f"DTEND:{_utc(datetime.fromisoformat(t['fin']))}",
            "SUMMARY:" + _esc(f"{servicio}: {mascota}" + (f" en {negocio['nombre']}" if negocio.get("nombre") else "")),
        ]
        lugar = ", ".join(x for x in (negocio.get("nombre"), negocio.get("direccion")) if x)
        if lugar:
            campos.append(f"LOCATION:{_esc(lugar)}")
        if t.get("motivo"):
            campos.append(f"DESCRIPTION:{_esc(t['motivo'])}")
        evento(campos, "-PT2H")

    for p in preventivos:
        dia = date.fromisoformat(p["proxima_en"])
        mascota = (p.get("mascota") or {}).get("nombre", "")
        que = NOMBRES_PREV.get(p["tipo"], "Preventivo")
        evento([
            f"UID:prev-{p['id']}@vete",
            f"DTSTART;VALUE=DATE:{dia:%Y%m%d}",
            f"DTEND;VALUE=DATE:{dia + timedelta(days=1):%Y%m%d}",
            "SUMMARY:" + _esc(f"{que} de {mascota}: {p['producto']}"),
            "TRANSP:TRANSPARENT",
        ], "-PT15H")

    for c in cuidados:
        mascota = (c.get("mascota") or {}).get("nombre", "")
        desde = date.fromisoformat(c["desde"])
        regla = f"RRULE:FREQ=DAILY;INTERVAL={c.get('cada_dias') or 1}"
        if c.get("hasta"):
            fin = datetime.combine(date.fromisoformat(c["hasta"]), datetime.max.time().replace(microsecond=0), ZONA)
            regla += f";UNTIL={_utc(fin)}"
        detalle = f" ({c['detalle']})" if c.get("detalle") else ""
        for h in sorted(set(c.get("horarios") or [])):
            hh, mm = (int(x) for x in h.split(":"))
            inicio = datetime.combine(desde, datetime.min.time(), ZONA).replace(hour=hh, minute=mm)
            evento([
                f"UID:cuidado-{c['id']}-{hh:02d}{mm:02d}@vete",
                f"DTSTART;TZID={TZID}:{inicio:%Y%m%dT%H%M%S}",
                f"DTEND;TZID={TZID}:{inicio + timedelta(minutes=15):%Y%m%dT%H%M%S}",
                regla,
                f"SUMMARY:{_esc(c['nombre'] + detalle + ' · ' + mascota)}",
                "TRANSP:TRANSPARENT",
            ])

    lineas.append("END:VCALENDAR")
    salida = []
    for l in lineas:
        salida.extend(_plegar(l))
    return "\r\n".join(salida) + "\r\n"


@router.get("/calendario/{token}.ics", dependencies=[Depends(limitar_calendario)], include_in_schema=False)
def ics(token: str):
    if not 20 <= len(token) <= 100:
        raise HTTPException(404, "Not Found")
    sb = sb_servicio()
    u = sb.table("usuarios").select("id").eq("calendario_token", _hash(token)).limit(1).execute().data
    if not u:
        raise HTTPException(404, "Not Found")
    uid = u[0]["id"]
    ids = [
        v["mascota_id"] for v in
        sb.table("mascota_tutores").select("mascota_id").eq("usuario_id", uid).eq("estado", "activo").execute().data
    ]
    ahora = datetime.now(ZONA)
    turnos, preventivos, cuidados = [], [], []
    if ids:
        turnos = (
            sb.table("turnos")
            .select("id, inicio, fin, motivo, mascota:mascotas(nombre), negocio:prestadores(nombre, direccion), servicio:servicios(nombre)")
            .in_("mascota_id", ids).in_("estado", ["pedido", "confirmado"])
            .gte("inicio", (ahora - timedelta(days=30)).isoformat()).lte("inicio", (ahora + timedelta(days=365)).isoformat())
            .limit(500).execute().data
        )
        todos = (
            sb.table("preventivos").select("id, mascota_id, tipo, producto, aplicada_en, proxima_en, mascota:mascotas(nombre)")
            .in_("mascota_id", ids).not_.is_("proxima_en", "null").order("aplicada_en", desc=True).limit(1000).execute().data
        )
        vistos = set()
        limite = (ahora.date() - timedelta(days=60)).isoformat()
        for p in todos:
            clave = (p["mascota_id"], p["tipo"], p["producto"].strip().lower())
            if clave in vistos:
                continue
            vistos.add(clave)
            if p["proxima_en"] >= limite:
                preventivos.append(p)
        cuidados = (
            sb.table("cuidados").select("id, nombre, detalle, horarios, cada_dias, desde, hasta, mascota:mascotas(nombre)")
            .in_("mascota_id", ids).eq("activo", True).limit(200).execute().data
        )
    return Response(
        content=armar_ics(turnos, preventivos, cuidados, ahora),
        media_type="text/calendar; charset=utf-8",
        headers={"Content-Disposition": 'inline; filename="vete.ics"'},
    )
