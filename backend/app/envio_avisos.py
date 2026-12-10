import html
import logging
from datetime import datetime, timedelta, timezone

import httpx

from config import config
from supabase_cliente import sb_servicio

log = logging.getLogger("uvicorn.error")

MAX_INTENTOS = 5


class ErrorEnvio(Exception):
    def __init__(self, mensaje: str, reintentar: bool = True):
        super().__init__(mensaje)
        self.reintentar = reintentar


def canales_activos() -> list[str]:
    c = config()
    canales = []
    if c.resend_api_key:
        canales.append("email")
    if c.twilio_account_sid and c.twilio_auth_token:
        canales.append("whatsapp")
    return canales


def _html(asunto: str, cuerpo: str, nombre: str | None) -> str:
    saludo = f"Hola {html.escape(nombre)}," if nombre else "Hola,"
    return f"""<!doctype html>
<html lang="es"><body style="margin:0;background:#F4F9EF;font-family:Arial,Helvetica,sans-serif;color:#1D2A17">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="padding:24px 12px">
<tr><td align="center">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:520px;background:#ffffff;border-radius:12px;overflow:hidden;border:1px solid #D3E6C9">
<tr><td style="background:#274E13;color:#F4F9EF;padding:16px 20px;font-size:20px;font-weight:bold">Vete</td></tr>
<tr><td style="padding:20px">
<h1 style="font-size:18px;margin:0 0 12px;color:#274E13">{html.escape(asunto)}</h1>
<p style="margin:0 0 8px">{saludo}</p>
<p style="margin:0 0 16px;line-height:1.5">{html.escape(cuerpo)}</p>
<p style="margin:0;font-size:12px;color:#4A5A43">Si no podés ir, avisale a la veterinaria.</p>
</td></tr>
<tr><td style="background:#B6D7A8;height:4px"></td></tr>
</table></td></tr></table></body></html>"""


def _enviar_email(n: dict) -> str:
    c = config()
    destino = c.avisos_redirigir_email or n["email"]
    if not destino:
        raise ErrorEnvio("Sin email de destino", reintentar=False)
    nombre = (n.get("datos") or {}).get("nombre")
    r = httpx.post(
        "https://api.resend.com/emails",
        headers={"Authorization": f"Bearer {c.resend_api_key}", "Idempotency-Key": n["id"]},
        json={
            "from": c.avisos_email_remitente,
            "to": [destino],
            "subject": n.get("asunto") or "Aviso de Vete",
            "html": _html(n.get("asunto") or "Aviso de Vete", n.get("cuerpo") or "", nombre),
            "text": f"{n.get('cuerpo') or ''}\n\nVete",
        },
        timeout=20,
    )
    if r.status_code >= 400:
        raise ErrorEnvio(f"Resend {r.status_code}: {r.text[:300]}", reintentar=r.status_code == 429 or r.status_code >= 500)
    return r.json().get("id", "")


def _enviar_whatsapp(n: dict) -> str:
    c = config()
    destino = c.avisos_redirigir_whatsapp or n.get("telefono")
    if not destino:
        raise ErrorEnvio("Sin celular de destino", reintentar=False)
    nombre = (n.get("datos") or {}).get("nombre")
    texto = f"{'Hola ' + nombre + '! ' if nombre else ''}{n.get('cuerpo') or ''}"
    r = httpx.post(
        f"https://api.twilio.com/2010-04-01/Accounts/{c.twilio_account_sid}/Messages.json",
        auth=(c.twilio_account_sid, c.twilio_auth_token),
        data={"From": c.twilio_whatsapp_desde, "To": f"whatsapp:{destino}", "Body": texto[:1500]},
        timeout=20,
    )
    if r.status_code >= 400:
        raise ErrorEnvio(f"Twilio {r.status_code}: {r.text[:300]}", reintentar=r.status_code == 429 or r.status_code >= 500)
    return r.json().get("sid", "")


def enviar_pendientes(limite: int = 50) -> dict:
    canales = canales_activos()
    resumen = {"enviadas": 0, "reintento": 0, "error": 0, "canales": canales}
    if not canales:
        return resumen
    sb = sb_servicio()
    lote = sb.rpc("reclamar_notificaciones", {"p_canales": canales, "p_limite": limite}).execute().data or []
    for n in lote:
        try:
            proveedor_id = _enviar_email(n) if n["canal"] == "email" else _enviar_whatsapp(n)
            sb.table("notificaciones").update({
                "estado": "enviada",
                "enviada_en": datetime.now(timezone.utc).isoformat(),
                "proveedor_id": proveedor_id,
                "error": None,
            }).eq("id", n["id"]).execute()
            resumen["enviadas"] += 1
        except Exception as e:
            intentos = (n.get("intentos") or 0) + 1
            reintentar = getattr(e, "reintentar", True) and intentos < MAX_INTENTOS
            log.warning("Aviso %s (%s) falló, intento %s: %s", n["id"], n["canal"], intentos, e)
            cambios = {"intentos": intentos, "error": str(e)[:500]}
            if reintentar:
                cambios.update({
                    "estado": "pendiente",
                    "programada_para": (datetime.now(timezone.utc) + timedelta(minutes=5 * intentos)).isoformat(),
                })
                resumen["reintento"] += 1
            else:
                cambios["estado"] = "error"
                resumen["error"] += 1
            sb.table("notificaciones").update(cambios).eq("id", n["id"]).execute()
    return resumen
