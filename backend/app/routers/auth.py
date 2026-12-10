from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field

from config import config
from deps import limitar_intentos, usuario_actual
from supabase_cliente import nuevo_cliente_auth, sb_servicio

router = APIRouter(prefix="/auth", tags=["auth"])


class Login(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)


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
        texto = str(e).lower()
        if "not confirmed" in texto:
            raise HTTPException(401, "Todavía no confirmaste tu email. Revisá tu correo")
        raise HTTPException(401, "Email o contraseña incorrectos")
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
        texto = str(e).lower()
        if "already" in texto:
            raise HTTPException(409, "Ese email ya tiene cuenta. Probá ingresar")
        raise HTTPException(400, "No se pudo crear la cuenta")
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
        "usuario": {k: usuario[k] for k in ("id", "email", "nombre", "telefono", "rol")},
        "prestadores": [{"rol": m["rol"], **m["prestador"]} for m in miembros.data if m.get("prestador")],
    }
