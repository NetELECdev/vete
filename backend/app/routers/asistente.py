import logging
from datetime import date, datetime
from functools import lru_cache
from typing import Literal
from uuid import UUID

import anthropic
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, model_validator

from avisos import ZONA
from config import config
from deps import Limitador, usuario_actual
from supabase_cliente import sb_servicio

router = APIRouter(tags=["asistente"])
log = logging.getLogger("vete.asistente")

limitar_ip = Limitador(30, 600, "Muchas preguntas seguidas. Esperá unos minutos")
MAX_MENSAJES = 20

SISTEMA = """Sos el asistente de cuidados de Vete, una app argentina que conecta a tutores de mascotas con veterinarias, cuidadores, comercios y refugios. Respondés en castellano rioplatense, con calidez y en pocas líneas: párrafos cortos o una lista breve cuando ayude. No uses tablas ni encabezados.

Tu alcance son los cuidados generales: alimentación, higiene, paseos y actividad, comportamiento y adiestramiento con refuerzo positivo, adaptación de una mascota nueva, viajes, calor y frío, enriquecimiento, y cómo prepararse para una consulta veterinaria.

No diagnosticás ni indicás medicamentos, dosis ni tratamientos, aunque te lo pidan: eso lo decide un veterinario que revise a la mascota. Si la pregunta es sobre un síntoma, explicá en términos generales qué puede estar pasando y qué observar, y recomendá consultar a su veterinaria.

Ante señales de urgencia (le cuesta respirar, encías pálidas o azuladas, convulsiones, sangrado que no para, panza hinchada con arcadas, un gato macho que no puede orinar, posible intoxicación, golpe o atropello, mucho decaimiento), empezá la respuesta diciendo que vaya ya a una guardia veterinaria. Podés sumar que en Vete, en Aprender → Primeros auxilios, hay qué hacer mientras llega.

Si te preguntan algo que no tiene que ver con mascotas, decí amablemente que solo ayudás con el cuidado de mascotas. Si no sabés algo o depende del caso, decilo. No inventes datos de Vete ni de negocios.

Cuando el tutor te da datos de su mascota, usalos para personalizar, sin repetirlos todos."""


@lru_cache
def _cliente() -> anthropic.Anthropic:
    return anthropic.Anthropic(api_key=config().anthropic_api_key, timeout=60, max_retries=2)


class Mensaje(BaseModel):
    rol: Literal["usuario", "asistente"]
    texto: str = Field(min_length=1, max_length=4000)


class Consulta(BaseModel):
    mensajes: list[Mensaje] = Field(min_length=1, max_length=MAX_MENSAJES)
    mascota_id: UUID | None = None

    @model_validator(mode="after")
    def validar(self):
        if self.mensajes[-1].rol != "usuario":
            raise ValueError("El último mensaje tiene que ser tuyo")
        if len(self.mensajes[-1].texto) > 1500:
            raise ValueError("La pregunta es muy larga: resumila en menos de 1500 letras")
        return self


def _edad(fecha: str | None) -> str | None:
    if not fecha:
        return None
    n = date.fromisoformat(fecha[:10])
    hoy = datetime.now(ZONA).date()
    meses = (hoy.year - n.year) * 12 + hoy.month - n.month - (1 if hoy.day < n.day else 0)
    return f"{max(meses, 0)} meses" if meses < 24 else f"{meses // 12} años"


def _contexto_mascota(usuario_id: str, mid: str) -> str:
    sb = sb_servicio()
    vinculo = (
        sb.table("mascota_tutores").select("id").eq("mascota_id", mid).eq("usuario_id", usuario_id)
        .eq("estado", "activo").limit(1).execute().data
    )
    if not vinculo:
        raise HTTPException(404, "No encontramos esa mascota entre las tuyas")
    m = (
        sb.table("mascotas").select("nombre, especie, raza, sexo, fecha_nacimiento, castrada")
        .eq("id", mid).limit(1).execute().data[0]
    )
    peso = (
        sb.table("mediciones").select("valor, medido_en").eq("mascota_id", mid).eq("tipo", "peso")
        .order("medido_en", desc=True).limit(1).execute().data
    )
    condiciones = (
        sb.table("condiciones").select("tipo, descripcion").eq("mascota_id", mid).eq("activa", True).limit(10).execute().data
    )
    datos = [
        f"Nombre: {m['nombre']}",
        f"Especie: {m['especie']}",
        f"Raza: {m['raza']}" if m.get("raza") else None,
        f"Sexo: {m['sexo']}" if m.get("sexo") != "desconocido" else None,
        f"Edad: {_edad(m.get('fecha_nacimiento'))}" if m.get("fecha_nacimiento") else None,
        {True: "Castrado/a", False: "No castrado/a"}.get(m.get("castrada")),
        f"Último peso: {float(peso[0]['valor']):g} kg" if peso else None,
        ("Alergias y condiciones: " + "; ".join(c["descripcion"] for c in condiciones)) if condiciones else None,
    ]
    return "Datos de la mascota sobre la que pregunta el tutor:\n" + "\n".join(d for d in datos if d)


def _dia() -> date:
    return datetime.now(ZONA).date()


@router.get("/asistente/estado")
def estado(usuario: dict = Depends(usuario_actual)):
    cfg = config()
    usados = (
        sb_servicio().table("asistente_uso").select("mensajes")
        .eq("usuario_id", usuario["id"]).eq("dia", _dia().isoformat()).limit(1).execute().data
    )
    hoy = usados[0]["mensajes"] if usados else 0
    return {"activo": bool(cfg.asistente_activo and cfg.anthropic_api_key), "restantes": max(cfg.asistente_mensajes_dia - hoy, 0)}


@router.post("/asistente", dependencies=[Depends(limitar_ip)])
def preguntar(datos: Consulta, usuario: dict = Depends(usuario_actual)):
    cfg = config()
    if not (cfg.asistente_activo and cfg.anthropic_api_key):
        raise HTTPException(503, "El asistente no está disponible por ahora")
    contexto = _contexto_mascota(usuario["id"], str(datos.mascota_id)) if datos.mascota_id else None
    dia = _dia()
    usados = sb_servicio().rpc(
        "reservar_mensaje_asistente",
        {"p_usuario": usuario["id"], "p_dia": dia.isoformat(), "p_limite": cfg.asistente_mensajes_dia},
    ).execute().data
    if not usados:
        raise HTTPException(429, f"Llegaste a las {cfg.asistente_mensajes_dia} preguntas de hoy. Mañana podés seguir")

    system = [{"type": "text", "text": SISTEMA}]
    if contexto:
        system.append({"type": "text", "text": contexto})
    historial = list(datos.mensajes)
    while historial[0].rol != "usuario":
        historial.pop(0)
    mensajes = [{"role": "user" if m.rol == "usuario" else "assistant", "content": m.texto} for m in historial]
    try:
        respuesta = _cliente().beta.messages.create(
            model=cfg.asistente_modelo,
            max_tokens=8000,
            system=system,
            messages=mensajes,
            output_config={"effort": "low"},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
    except anthropic.RateLimitError:
        raise HTTPException(503, "El asistente está con mucha demanda. Probá en un rato")
    except anthropic.AuthenticationError:
        log.error("La clave de Anthropic no es válida")
        raise HTTPException(503, "El asistente no está disponible por ahora")
    except anthropic.APIStatusError as e:
        log.error("Error de la API de Anthropic %s: %s", e.status_code, e.message)
        raise HTTPException(502, "El asistente no pudo responder. Probá de nuevo")
    except anthropic.APIConnectionError:
        raise HTTPException(502, "No pudimos conectar con el asistente. Probá de nuevo")

    uso = respuesta.usage
    try:
        sb_servicio().rpc("sumar_tokens_asistente", {
            "p_usuario": usuario["id"], "p_dia": dia.isoformat(),
            "p_entrada": (uso.input_tokens or 0) + (uso.cache_read_input_tokens or 0) + (uso.cache_creation_input_tokens or 0),
            "p_salida": uso.output_tokens or 0,
        }).execute()
    except Exception:
        log.exception("No se pudo registrar el uso del asistente")

    if respuesta.stop_reason == "refusal":
        texto = "Sobre eso no puedo ayudarte. Si es por la salud de tu mascota, consultá a tu veterinaria."
    else:
        texto = "\n\n".join(b.text for b in respuesta.content if b.type == "text").strip()
        if not texto:
            texto = "No me salió una respuesta. ¿Probás preguntarlo de otra forma?"
        elif respuesta.stop_reason == "max_tokens":
            texto += "\n\n(La respuesta quedó cortada. Pedime que siga si te sirve.)"
    return {"texto": texto, "restantes": max(cfg.asistente_mensajes_dia - usados, 0)}
