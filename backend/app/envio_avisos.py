import html
import json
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
    if c.whatsapp_activo:
        canales.append("whatsapp")
    return canales


PIES = {
    "turno_confirmado": "Si no podés ir, avisale a la veterinaria.",
    "turno_recordatorio": "Si no podés ir, avisale a la veterinaria.",
    "turno_reprogramado": "Si el nuevo horario no te sirve, avisale a la veterinaria.",
    "turno_cancelado": "Podés pedir otro turno desde Vete.",
    "preventivo_proximo": "Si ya se la aplicaste, avisale a la veterinaria para que lo registre.",
    "turno_online_negocio": "Si no podés atenderlo, cancelalo o cambialo desde la agenda y le avisamos al tutor.",
    "turno_cancelado_negocio": "No hace falta que hagas nada: el horario ya quedó libre.",
    "invitacion_tutor": "Si no tenés mascotas atendidas ahí, ignorá este correo.",
    "invitacion_familiar": "Si no conocés a quien te invitó, ignorá este correo.",
    "peso_fuera_de_rango": "El rango de peso lo podés cambiar en la pestaña Peso de la mascota.",
    "pedir_resena": "Solo pueden opinar quienes tuvieron un turno atendido.",
    "pedido_receta_negocio": "Respondelo desde la pestaña Recetas del panel de tu negocio.",
    "pedido_receta_respuesta": "Si tenés dudas, comunicate con la veterinaria.",
    "cuidado_hora": "Podés apagar estos avisos desde la pestaña Cuidados de la mascota.",
    "pedido_nuevo_negocio": "Confirmalo o cancelalo desde la pestaña Pedidos del panel de tu negocio.",
    "pedido_cancelado_negocio": "El stock de los productos ya se repuso solo.",
    "pedido_recibido": "Mientras el comercio no lo confirme, lo podés cancelar desde Mi cuenta.",
    "pedido_confirmado": "Si tenés dudas sobre tu pedido, comunicate con el comercio.",
    "pedido_listo": "Si tenés dudas sobre tu pedido, comunicate con el comercio.",
    "pedido_enviado": "Si tenés dudas sobre tu pedido, comunicate con el comercio.",
    "pedido_entregado": "Si hubo algún problema, comunicate con el comercio.",
    "pedido_cancelado": "Si tenés dudas, comunicate con el comercio.",
    "estadia_pedida_negocio": "Confirmala o rechazala desde la pestaña Estadías del panel de tu negocio.",
    "estadia_cancelada_negocio": "No hace falta que hagas nada: el lugar ya quedó libre.",
    "estadia_pedida": "Mientras no te confirmen, lo podés cancelar desde Mi cuenta.",
    "estadia_confirmada": "Si no podés llevarla, cancelá la reserva desde Mi cuenta para liberar el lugar.",
    "estadia_rechazada": "Podés buscar otro lugar en Explorar.",
    "estadia_cancelada": "Si tenés dudas, comunicate con el lugar.",
    "estadia_finalizada": "Si querés, dejá tu opinión sobre el lugar.",
    "paseo_empezado": "El recorrido se actualiza mientras quien lo pasea tenga Vete abierto en el celular.",
    "paseo_terminado": "Si algo no te cerró, escribile desde los mensajes del turno.",
    "adopcion_solicitud": "Respondé desde la pestaña Adopciones del panel: podés pasarla a charla o rechazarla.",
    "adopcion_cancelada_negocio": "No hace falta que hagas nada.",
    "adopcion_en_charla": "Si ya no te interesa, cancelá la solicitud desde Mi cuenta.",
    "adopcion_rechazada": "Podés ver otras mascotas en adopción en Vete.",
    "adopcion_entregada": "Gracias por adoptar.",
    "campana_aporte": "Cuando lo recibas, confirmalo desde la pestaña Campañas del panel: a la persona le llega un agradecimiento.",
    "campana_gracias": "Podés ver otras campañas en Vete.",
    "perdida_contacto": "Tu email no se le muestra a quien te escribió: respondele vos con los datos que dejó. Si ya apareció, marcá el aviso como resuelto desde Mi cuenta.",
    "perdida_reportada": "Podés ocultarlo o mantenerlo desde la página del aviso.",
    "placa_hallazgo": "Respondé cuanto antes. Si ya la tenés con vos, no hace falta que hagas nada más.",
    "lugar_propuesto": "Aprobalo, rechazalo o corregí los datos desde Lugares pet friendly en el panel de administración.",
    "lugar_aprobado": "Si ves que deja de aceptar mascotas, avisalo desde la ficha del lugar.",
    "lugar_rechazado": "Podés proponer otros lugares cuando quieras.",
    "chat_mensaje": "Respondé desde Vete con el botón. Si llegan más mensajes seguidos, te avisamos una sola vez cada media hora.",
}


def _html(asunto: str, cuerpo: str, nombre: str | None, tipo: str | None = None, link: str | None = None) -> str:
    pie = PIES.get(tipo or "", "")
    saludo = f"Hola {html.escape(nombre)}," if nombre else "Hola,"
    boton = ""
    if link and link.startswith(("https://", "http://localhost")):
        if link in cuerpo:
            cuerpo = cuerpo.replace(f": {link}", ".").replace(link, "")
        boton = (
            f'<p style="margin:0 0 16px"><a href="{html.escape(link)}" style="background:#274E13;color:#F4F9EF;'
            'padding:10px 18px;border-radius:8px;text-decoration:none;font-weight:bold;display:inline-block">Abrir en Vete</a></p>'
        )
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
{boton}
{f'<p style="margin:0;font-size:12px;color:#4A5A43">{html.escape(pie)}</p>' if pie else ""}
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
            "html": _html(n.get("asunto") or "Aviso de Vete", n.get("cuerpo") or "", nombre, n.get("tipo"), (n.get("datos") or {}).get("link")),
            "text": f"{n.get('cuerpo') or ''}\n\nVete",
        },
        timeout=20,
    )
    if r.status_code >= 400:
        raise ErrorEnvio(f"Resend {r.status_code}: {r.text[:300]}", reintentar=r.status_code == 429 or r.status_code >= 500)
    return r.json().get("id", "")


def _plantilla(tipo: str | None) -> dict | None:
    crudo = config().twilio_plantillas.strip()
    if not crudo:
        return None
    try:
        plantillas = json.loads(crudo)
    except json.JSONDecodeError:
        raise ErrorEnvio("TWILIO_PLANTILLAS no es un JSON válido", reintentar=False)
    return plantillas.get(tipo or "") or plantillas.get("default")


def numero_whatsapp(numero: str) -> str:
    if config().whatsapp_ar_sin_9 and numero.startswith("+549"):
        return "+54" + numero[4:]
    return numero


def _enviar_whatsapp(n: dict) -> str:
    c = config()
    destino = c.avisos_redirigir_whatsapp or n.get("telefono")
    if not destino:
        raise ErrorEnvio("Sin celular de destino", reintentar=False)
    datos = n.get("datos") or {}
    nombre = datos.get("nombre")
    texto = f"{'Hola ' + nombre + '! ' if nombre else ''}{n.get('cuerpo') or ''}"
    cuerpo = {"From": c.twilio_whatsapp_desde, "To": f"whatsapp:{numero_whatsapp(destino)}"}
    plantilla = _plantilla(n.get("tipo"))
    if plantilla:
        valores = {**datos, "texto": n.get("cuerpo") or "", "asunto": n.get("asunto") or ""}
        variables = {str(i + 1): str(valores.get(clave) or "-")[:300] for i, clave in enumerate(plantilla.get("variables", []))}
        cuerpo["ContentSid"] = plantilla["sid"]
        if variables:
            cuerpo["ContentVariables"] = json.dumps(variables, ensure_ascii=False)
    else:
        cuerpo["Body"] = texto[:1500]
    r = httpx.post(
        f"https://api.twilio.com/2010-04-01/Accounts/{c.twilio_account_sid}/Messages.json",
        auth=(c.twilio_account_sid, c.twilio_auth_token),
        data=cuerpo,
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
    try:
        from cuidados import generar_avisos

        resumen["cuidados"] = generar_avisos()
    except Exception:
        log.exception("No se pudieron generar los avisos de cuidados")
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
