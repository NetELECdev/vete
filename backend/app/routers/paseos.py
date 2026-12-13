import math
from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from avisos import avisar_usuario
from config import config
from deps import TODOS_LOS_ROLES, Limitador, exigir_rol, rol_en_prestador, usuario_actual
from routers.mensajes import CUIDADORES, _tutores_activos
from supabase_cliente import sb_servicio

router = APIRouter(tags=["paseos"])

limitar_puntos = Limitador(30, 60, "Demasiados envíos de ubicación seguidos")
MINUTOS_ANTES = 30
HORAS_DESPUES = 2
HORAS_MAXIMAS = 4
MAX_PUNTOS = 3000
PRECISION_MAXIMA_M = 60
MOVIMIENTO_MINIMO_M = 5
VELOCIDAD_MAXIMA_MS = 12
SEGUNDOS_SIN_MOVER = 60


def _ahora() -> datetime:
    return datetime.now(timezone.utc)


def distancia_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    r = 6_371_000
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def _turno(tid: str) -> dict:
    res = (
        sb_servicio().table("turnos")
        .select("id, prestador_id, mascota_id, creado_por, estado, inicio, fin, "
                "mascota:mascotas(nombre), servicio:servicios(nombre), negocio:prestadores(nombre, tipo)")
        .eq("id", tid).limit(1).execute().data
    )
    if not res or (res[0].get("negocio") or {}).get("tipo") not in CUIDADORES:
        raise HTTPException(404, "No encontramos ese paseo")
    return res[0]


def _recorrido(tid: str) -> dict | None:
    res = sb_servicio().table("paseo_recorridos").select("*").eq("turno_id", tid).limit(1).execute().data
    return res[0] if res else None


def _tutor_destino(turno: dict) -> str | None:
    tutores = _tutores_activos(turno["mascota_id"])
    if turno.get("creado_por") in tutores:
        return turno["creado_por"]
    return next(iter(sorted(tutores)), None)


def _link(tid: str) -> str:
    return f"{config().frontend_url}/paseo/{tid}"


def _resumen(rec: dict) -> dict:
    inicio = datetime.fromisoformat(rec["iniciado_en"])
    fin = datetime.fromisoformat(rec["terminado_en"]) if rec.get("terminado_en") else _ahora()
    return {
        "id": rec["id"],
        "iniciado_en": rec["iniciado_en"],
        "terminado_en": rec.get("terminado_en"),
        "distancia_m": float(rec["distancia_m"]),
        "minutos": max(0, round((fin - inicio).total_seconds() / 60)),
        "puntos": rec["puntos"],
        "ultimo": {"lat": rec["ultimo_lat"], "lng": rec["ultimo_lng"], "en": rec["ultimo_en"]} if rec.get("ultimo_lat") is not None else None,
    }


def _vencido(rec: dict) -> bool:
    return datetime.fromisoformat(rec["iniciado_en"]) < _ahora() - timedelta(hours=HORAS_MAXIMAS)


def _cerrar(rec: dict) -> dict:
    fin = min(_ahora(), datetime.fromisoformat(rec["iniciado_en"]) + timedelta(hours=HORAS_MAXIMAS))
    res = (
        sb_servicio().table("paseo_recorridos").update({"terminado_en": fin.isoformat()})
        .eq("id", rec["id"]).is_("terminado_en", "null").execute().data
    )
    return res[0] if res else _recorrido(rec["turno_id"]) or rec


@router.get("/paseos/{turno_id}")
def ver(turno_id: UUID, desde: datetime | None = None, usuario: dict = Depends(usuario_actual)):
    tid = str(turno_id)
    turno = _turno(tid)
    if rol_en_prestador(usuario["id"], turno["prestador_id"]):
        lado = "negocio"
    elif usuario["id"] in _tutores_activos(turno["mascota_id"]):
        lado = "tutor"
    else:
        raise HTTPException(404, "No encontramos ese paseo")
    rec = _recorrido(tid)
    if rec and not rec.get("terminado_en") and _vencido(rec):
        rec = _cerrar(rec)
    puntos = []
    if rec:
        q = sb_servicio().table("paseo_puntos").select("lat, lng, registrado_en").eq("recorrido_id", rec["id"])
        if desde:
            q = q.gt("registrado_en", desde.isoformat())
        puntos = q.order("registrado_en").limit(MAX_PUNTOS).execute().data
    inicio = datetime.fromisoformat(turno["inicio"])
    fin = datetime.fromisoformat(turno["fin"])
    ahora = _ahora()
    return {
        "turno_id": tid,
        "prestador_id": turno["prestador_id"],
        "lado": lado,
        "mascota": (turno.get("mascota") or {}).get("nombre"),
        "negocio": (turno.get("negocio") or {}).get("nombre"),
        "servicio": (turno.get("servicio") or {}).get("nombre"),
        "inicio": turno["inicio"],
        "estado_turno": turno["estado"],
        "se_puede_empezar": (
            lado == "negocio" and not rec and turno["estado"] in ("pedido", "confirmado")
            and inicio - timedelta(minutes=MINUTOS_ANTES) <= ahora <= fin + timedelta(hours=HORAS_DESPUES)
        ),
        "recorrido": _resumen(rec) if rec else None,
        "puntos": puntos,
    }


@router.post("/prestadores/{prestador_id}/paseos/{turno_id}/empezar", status_code=201)
def empezar(prestador_id: UUID, turno_id: UUID, usuario: dict = Depends(usuario_actual)):
    pid, tid = str(prestador_id), str(turno_id)
    exigir_rol(usuario, pid, TODOS_LOS_ROLES)
    turno = _turno(tid)
    if turno["prestador_id"] != pid:
        raise HTTPException(404, "Ese turno no es de este negocio")
    if turno["estado"] not in ("pedido", "confirmado"):
        raise HTTPException(409, "Ese turno no está activo")
    inicio, fin, ahora = datetime.fromisoformat(turno["inicio"]), datetime.fromisoformat(turno["fin"]), _ahora()
    if ahora < inicio - timedelta(minutes=MINUTOS_ANTES):
        raise HTTPException(409, f"El paseo se puede empezar desde {MINUTOS_ANTES} minutos antes del turno")
    if ahora > fin + timedelta(hours=HORAS_DESPUES):
        raise HTTPException(409, "Ya pasó el horario de este turno")
    if _recorrido(tid):
        raise HTTPException(409, "Este paseo ya se empezó")
    try:
        rec = sb_servicio().table("paseo_recorridos").insert({
            "turno_id": tid, "prestador_id": pid, "iniciado_por": usuario["id"],
        }).execute().data[0]
    except Exception:
        raise HTTPException(409, "Este paseo ya se empezó")
    if turno["estado"] == "pedido":
        sb_servicio().table("turnos").update({"estado": "confirmado"}).eq("id", tid).execute()
    destino = _tutor_destino(turno)
    if destino:
        mascota = (turno.get("mascota") or {}).get("nombre", "Tu mascota")
        avisar_usuario(
            destino, "paseo_empezado", f"{mascota} salió a pasear",
            f"{(turno.get('negocio') or {}).get('nombre')} empezó el paseo de {mascota}. Podés seguir el recorrido en el mapa.",
            {"turno_id": tid, "link": _link(tid)},
        )
    return _resumen(rec)


class Punto(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
    precision: float | None = Field(default=None, ge=0, le=100_000)
    en: datetime


class Lote(BaseModel):
    puntos: list[Punto] = Field(min_length=1, max_length=200)


def filtrar(puntos: list[Punto], ultimo: tuple[float, float] | None, ultimo_en: datetime | None, ahora: datetime):
    nuevos, suma = [], 0.0
    for p in sorted(puntos, key=lambda x: x.en):
        en = p.en if p.en.tzinfo else p.en.replace(tzinfo=timezone.utc)
        if en > ahora + timedelta(minutes=2) or (ultimo_en and en <= ultimo_en):
            continue
        if p.precision is not None and p.precision > PRECISION_MAXIMA_M:
            continue
        actual = (p.lat, p.lng)
        if ultimo and ultimo_en:
            d = distancia_m(ultimo, actual)
            segundos = max((en - ultimo_en).total_seconds(), 1)
            if d / segundos > VELOCIDAD_MAXIMA_MS:
                continue
            if d < MOVIMIENTO_MINIMO_M and segundos < SEGUNDOS_SIN_MOVER:
                continue
            if d >= MOVIMIENTO_MINIMO_M:
                suma += d
        nuevos.append((actual, en, p.precision))
        ultimo, ultimo_en = actual, en
    return nuevos, suma, ultimo, ultimo_en


@router.post("/prestadores/{prestador_id}/paseos/{turno_id}/puntos", dependencies=[Depends(limitar_puntos)])
def sumar_puntos(prestador_id: UUID, turno_id: UUID, lote: Lote, usuario: dict = Depends(usuario_actual)):
    pid, tid = str(prestador_id), str(turno_id)
    exigir_rol(usuario, pid, TODOS_LOS_ROLES)
    rec = _recorrido(tid)
    if not rec or rec["prestador_id"] != pid:
        raise HTTPException(404, "Ese paseo no está empezado")
    if rec.get("terminado_en"):
        raise HTTPException(409, "El paseo ya terminó")
    if _vencido(rec):
        _cerrar(rec)
        raise HTTPException(409, f"El paseo se cerró solo después de {HORAS_MAXIMAS} horas")
    if rec["puntos"] >= MAX_PUNTOS:
        raise HTTPException(409, "El recorrido llegó al máximo de puntos")
    ultimo = (rec["ultimo_lat"], rec["ultimo_lng"]) if rec.get("ultimo_lat") is not None else None
    ultimo_en = datetime.fromisoformat(rec["ultimo_en"]) if rec.get("ultimo_en") else None
    nuevos, suma, ultimo, ultimo_en = filtrar(lote.puntos, ultimo, ultimo_en, _ahora())
    nuevos = nuevos[: MAX_PUNTOS - rec["puntos"]]
    if nuevos:
        sb_servicio().table("paseo_puntos").insert([
            {"recorrido_id": rec["id"], "lat": a[0], "lng": a[1], "precision_m": prec, "registrado_en": en.isoformat()}
            for a, en, prec in nuevos
        ]).execute()
        rec = sb_servicio().table("paseo_recorridos").update({
            "distancia_m": round(float(rec["distancia_m"]) + suma, 1),
            "puntos": rec["puntos"] + len(nuevos),
            "ultimo_lat": ultimo[0], "ultimo_lng": ultimo[1], "ultimo_en": ultimo_en.isoformat(),
        }).eq("id", rec["id"]).execute().data[0]
    return {**_resumen(rec), "aceptados": len(nuevos)}


@router.post("/prestadores/{prestador_id}/paseos/{turno_id}/terminar")
def terminar(prestador_id: UUID, turno_id: UUID, usuario: dict = Depends(usuario_actual)):
    pid, tid = str(prestador_id), str(turno_id)
    exigir_rol(usuario, pid, TODOS_LOS_ROLES)
    rec = _recorrido(tid)
    if not rec or rec["prestador_id"] != pid:
        raise HTTPException(404, "Ese paseo no está empezado")
    if rec.get("terminado_en"):
        return _resumen(rec)
    rec = _cerrar(rec)
    turno = _turno(tid)
    if turno["estado"] in ("pedido", "confirmado"):
        sb_servicio().table("turnos").update({"estado": "atendido"}).eq("id", tid).execute()
    destino = _tutor_destino(turno)
    if destino:
        r = _resumen(rec)
        km = f"{r['distancia_m'] / 1000:.1f}".replace(".", ",")
        mascota = (turno.get("mascota") or {}).get("nombre", "Tu mascota")
        avisar_usuario(
            destino, "paseo_terminado", f"{mascota} volvió del paseo",
            f"Terminó el paseo de {mascota}: {km} km en {r['minutos']} minutos. Mirá el recorrido en el mapa.",
            {"turno_id": tid, "link": _link(tid)},
        )
    return _resumen(rec)
