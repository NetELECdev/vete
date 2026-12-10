import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field

from config import config
from deps import limitar_intentos, usuario_actual
from supabase_cliente import nuevo_cliente_auth, sb_servicio

router = APIRouter(prefix="/auth", tags=["auth"])

log = logging.getLogger("uvicorn.error")

_MENSAJES = {
    "email_exists": (409, "Ese email ya tiene cuenta. Probá ingresar"),
    "user_already_exists": (409, "Ese email ya tiene cuenta. Probá ingresar"),
    "weak_password": (400, "La contraseña es muy débil. Usá al menos 8 caracteres, con letras y números"),
    "email_address_invalid": (400, "Ese email no es válido"),
    "email_address_not_authorized": (400, "Supabase no deja mandar el mail de confirmación a esa dirección. Falta configurar el SMTP propio"),
    "signup_disabled": (403, "El registro de cuentas nuevas está deshabilitado en Supabase"),
    "email_provider_disabled": (403, "El ingreso con email está deshabilitado en Supabase"),
    "over_email_send_rate_limit": (429, "Se mandaron demasiados mails de confirmación. Esperá un rato y probá de nuevo"),
    "over_request_rate_limit": (429, "Demasiados intentos. Esperá un rato y probá de nuevo"),
    "email_not_confirmed": (401, "Todavía no confirmaste tu email. Revisá tu correo"),
    "invalid_credentials": (401, "Email o contraseña incorrectos"),
}


def _error_auth(e: Exception, accion: str, por_defecto: tuple[int, str]) -> HTTPException:
    codigo = getattr(e, "code", None)
    estado = getattr(e, "status", None)
    log.warning("Supabase Auth falló en %s: code=%s status=%s mensaje=%s", accion, codigo, estado, e)
    if codigo in _MENSAJES:
        return HTTPException(*_MENSAJES[codigo])
    texto = str(e).lower()
    if "invalid api key" in texto or "no api key" in texto:
        return HTTPException(500, "La clave de Supabase del backend está mal. Revisá SUPABASE_ANON_KEY en el .env")
    if "database error" in texto:
        return HTTPException(500, "Supabase no pudo guardar el usuario. Revisá el trigger al_crear_usuario_auth")
    if "sending" in texto and "email" in texto:
        return HTTPException(500, "Supabase no pudo mandar el mail de confirmación. Revisá la configuración de email")
    return HTTPException(*por_defecto)


class Login(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)


class Perfil(BaseModel):
    nombre: str = Field(min_length=2, max_length=80)
    telefono: str | None = Field(default=None, pattern=r"^\+[1-9]\d{7,14}$")
    whatsapp_acepta: bool = False


class Registro(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    nombre: str = Field(min_length=2, max_length=80)


def _sesion(r) -> dict:
    s = r.session
    return {
        "access_token": s.access_token,
        "refresh_token": s.refresh_token,
        "expires_at": s.expires_at,
    }


@router.post("/login", dependencies=[Depends(limitar_intentos)])
def login(datos: Login):
    try:
        r = nuevo_cliente_auth().auth.sign_in_with_password(
            {"email": datos.email, "password": datos.password}
        )
    except Exception as e:
        raise _error_auth(e, "login", (401, "Email o contraseña incorrectos"))
    if not r.session:
        raise HTTPException(401, "Email o contraseña incorrectos")
    return _sesion(r)


@router.post("/registro", dependencies=[Depends(limitar_intentos)])
def registro(datos: Registro):
    try:
        r = nuevo_cliente_auth().auth.sign_up(
            {
                "email": datos.email,
                "password": datos.password,
                "options": {
                    "data": {"full_name": datos.nombre.strip()},
                    "email_redirect_to": f"{config().frontend_url}/auth/callback",
                },
            }
        )
    except Exception as e:
        raise _error_auth(e, "registro", (400, "No se pudo crear la cuenta"))
    if r.session:
        return {"confirmar_email": False, **_sesion(r)}
    return {"confirmar_email": True}


@router.get("/yo")
def yo(usuario: dict = Depends(usuario_actual)):
    miembros = (
        sb_servicio()
        .table("prestador_miembros")
        .select("rol, prestador:prestadores(id, nombre, tipo, estado)")
        .eq("usuario_id", usuario["id"])
        .eq("activo", True)
        .execute()
    )
    return {
        "usuario": {k: usuario.get(k) for k in ("id", "email", "nombre", "telefono", "rol", "whatsapp_acepta")},
        "prestadores": [{"rol": m["rol"], **m["prestador"]} for m in miembros.data if m.get("prestador")],
    }


@router.put("/yo")
def editar_perfil(datos: Perfil, usuario: dict = Depends(usuario_actual)):
    if datos.whatsapp_acepta and not datos.telefono:
        raise HTTPException(400, "Para recibir avisos por WhatsApp cargá tu celular")
    cambios = {
        "nombre": datos.nombre.strip(),
        "telefono": datos.telefono,
        "whatsapp_acepta": datos.whatsapp_acepta,
    }
    if datos.whatsapp_acepta and not usuario.get("whatsapp_acepta"):
        cambios["whatsapp_acepta_en"] = datetime.now(timezone.utc).isoformat()
    if not datos.whatsapp_acepta:
        cambios["whatsapp_acepta_en"] = None
    sb_servicio().table("usuarios").update(cambios).eq("id", usuario["id"]).execute()
    return yo({**usuario, **cambios})
