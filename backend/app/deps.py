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


def ip_cliente(request: Request) -> str:
    for cabecera in ("cf-connecting-ip", "true-client-ip"):
        valor = request.headers.get(cabecera, "").strip()
        if valor:
            return valor
    reenviada = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    return reenviada or (request.client.host if request.client else "desconocida")


class Limitador:
    def __init__(self, maximo: int, ventana_seg: int, mensaje: str):
        self.maximo = maximo
        self.ventana = ventana_seg
        self.mensaje = mensaje
        self.registro: dict[str, deque] = defaultdict(deque)

    def __call__(self, request: Request) -> None:
        ip = ip_cliente(request)
        ahora = time.monotonic()
        cola = self.registro[ip]
        while cola and ahora - cola[0] > self.ventana:
            cola.popleft()
        if len(cola) >= self.maximo:
            raise HTTPException(429, self.mensaje)
        cola.append(ahora)
        if len(self.registro) > 10000:
            for clave in [k for k, v in self.registro.items() if not v or ahora - v[-1] > self.ventana]:
                del self.registro[clave]


limitar_intentos = Limitador(10, 300, "Demasiados intentos. Probá de nuevo en unos minutos")
limitar_publico = Limitador(120, 60, "Demasiadas consultas seguidas. Esperá un momento")


def exigir_rol(usuario: dict, prestador_id: str, roles: set[str]) -> str | None:
    if usuario.get("rol") == "admin":
        return "admin"
    rol = rol_en_prestador(usuario["id"], prestador_id)
    if rol not in roles:
        raise HTTPException(403, "No tenés permiso sobre este negocio")
    return rol


TODOS_LOS_ROLES = {"titular", "profesional", "recepcion"}
