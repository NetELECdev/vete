import time
from collections import defaultdict, deque

from fastapi import Depends, Header, HTTPException, Request

from supabase_cliente import nuevo_cliente_auth, sb_servicio


def usuario_actual(authorization: str | None = Header(default=None)) -> dict:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Falta iniciar sesión")
    token = authorization.split(" ", 1)[1].strip()
    try:
        r = nuevo_cliente_auth().auth.get_user(token)
    except Exception:
        raise HTTPException(401, "La sesión venció, volvé a ingresar")
    if not r or not r.user:
        raise HTTPException(401, "La sesión venció, volvé a ingresar")
    res = sb_servicio().table("usuarios").select("*").eq("id", r.user.id).limit(1).execute()
    if not res.data:
        raise HTTPException(401, "El usuario no está registrado en Vete")
    return res.data[0]


def solo_admin(usuario: dict = Depends(usuario_actual)) -> dict:
    if usuario.get("rol") != "admin":
        raise HTTPException(403, "Solo para administradores")
    return usuario


def rol_en_prestador(usuario_id: str, prestador_id: str) -> str | None:
    res = (
        sb_servicio()
        .table("prestador_miembros")
        .select("rol")
        .eq("prestador_id", prestador_id)
        .eq("usuario_id", usuario_id)
        .eq("activo", True)
        .limit(1)
        .execute()
    )
    return res.data[0]["rol"] if res.data else None


_intentos: dict[str, deque] = defaultdict(deque)
_VENTANA_SEG = 300
_MAX_INTENTOS = 10


def limitar_intentos(request: Request) -> None:
    ip = request.headers.get("x-forwarded-for", "").split(",")[0].strip() or (
        request.client.host if request.client else "desconocida"
    )
    ahora = time.monotonic()
    cola = _intentos[ip]
    while cola and ahora - cola[0] > _VENTANA_SEG:
        cola.popleft()
    if len(cola) >= _MAX_INTENTOS:
        raise HTTPException(429, "Demasiados intentos. Probá de nuevo en unos minutos")
    cola.append(ahora)
