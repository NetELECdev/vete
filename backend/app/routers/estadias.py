from datetime import date, datetime, timedelta
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field, model_validator

from avisos import ZONA, avisar_miembros, avisar_usuario
from config import config
from deps import TODOS_LOS_ROLES, Limitador, exigir_rol, limitar_publico, usuario_actual
from routers.pedidos import _error_vete
from routers.reservas import _mis_mascotas
from supabase_cliente import sb_servicio

router = APIRouter(tags=["estadías"])

limitar_pedidos = Limitador(10, 3600, "Pediste muchas estadías seguidas. Probá más tarde")
GESTIONAN = {"titular", "recepcion"}
MAX_DIAS = 60
MAX_PENDIENTES = 3
CAMPOS = (
    "id, prestador_id, servicio_id, mascota_id, usuario_id, desde, hasta, unidades, precio_unitario, precio_total, "
    "estado, notas, respuesta, cancelada_por, creado_en, "
    "servicio:servicios(nombre, unidad_precio), mascota:mascotas(nombre, especie, raza)"
)
UNIDAD = {"noche": ("noche", "noches"), "dia": ("día", "días")}


def _hoy() -> date:
    return datetime.now(ZONA).date()


def _fecha(d: str | date) -> str:
    d = date.fromisoformat(str(d)[:10]) if not isinstance(d, date) else d
    return d.strftime("%d/%m/%Y")


def _plata(n) -> str:
    return "$" + f"{round(float(n)):,}".replace(",", ".")


def _unidades(unidad: str, desde: date, hasta: date) -> int:
    return (hasta - desde).days if unidad == "noche" else (hasta - desde).days + 1


def _servicio_estadia(pid: str, sid: str) -> dict:
    res = (
        sb_servicio().table("servicios")
        .select("id, nombre, precio, unidad_precio, capacidad, activo, modalidad, prestador:prestadores(id, nombre, estado, especies_aceptadas)")
        .eq("id", sid).eq("prestador_id", pid).limit(1).execute().data
    )
    if not res or not res[0]["activo"] or res[0]["modalidad"] != "estadia" or (res[0].get("prestador") or {}).get("estado") != "aprobado":
        raise HTTPException(404, "Ese servicio no está disponible")
    return res[0]


def _validar_fechas(unidad: str, desde: date, hasta: date) -> int:
    if desde < _hoy():
        raise HTTPException(422, "La fecha de inicio ya pasó")
    if desde > _hoy() + timedelta(days=180):
        raise HTTPException(422, "Se puede pedir hasta 6 meses antes")
    if unidad == "noche" and hasta <= desde:
        raise HTTPException(422, "La salida tiene que ser después de la llegada")
    if hasta < desde:
        raise HTTPException(422, "La fecha de fin es anterior a la de inicio")
    unidades = _unidades(unidad, desde, hasta)
    if unidades > MAX_DIAS:
        raise HTTPException(422, f"Se puede pedir hasta {MAX_DIAS} {UNIDAD[unidad][1]} seguidas")
    return unidades


def _cupo(sid: str, desde: date, hasta: date) -> int | None:
    return sb_servicio().rpc("cupo_estadia", {"p_servicio": sid, "p_desde": desde.isoformat(), "p_hasta": hasta.isoformat()}).execute().data


@router.get("/publico/prestadores/{prestador_id}/estadias/disponibilidad", dependencies=[Depends(limitar_publico)])
def disponibilidad(
    prestador_id: UUID,
    response: Response,
    servicio_id: UUID,
    desde: date,
    hasta: date,
):
    serv = _servicio_estadia(str(prestador_id), str(servicio_id))
    unidades = _validar_fechas(serv["unidad_precio"], desde, hasta)
    libres = _cupo(serv["id"], desde, hasta)
    precio = float(serv["precio"]) if serv.get("precio") is not None else None
    response.headers["Cache-Control"] = "no-store"
    return {
        "disponible": libres is None or libres > 0,
        "lugares": libres,
        "unidades": unidades,
        "unidad": serv["unidad_precio"],
        "precio_unitario": precio,
        "precio_total": round(precio * unidades, 2) if precio is not None else None,
    }


class PedidoEstadia(BaseModel):
    prestador_id: UUID
    servicio_id: UUID
    mascota_id: UUID
    desde: date
    hasta: date
    notas: str | None = Field(default=None, max_length=1000)


@router.post("/estadias", status_code=201, dependencies=[Depends(limitar_pedidos)])
def pedir(datos: PedidoEstadia, usuario: dict = Depends(usuario_actual)):
    pid, sid, mid = str(datos.prestador_id), str(datos.servicio_id), str(datos.mascota_id)
    serv = _servicio_estadia(pid, sid)
    mascota = next((m for m in _mis_mascotas(usuario["id"]) if m["id"] == mid), None)
    if not mascota:
        raise HTTPException(403, "Esa mascota no está a tu nombre")
    especies = (serv.get("prestador") or {}).get("especies_aceptadas") or []
    if especies and mascota["especie"] not in especies:
        raise HTTPException(409, "Este lugar no recibe esa especie")
    unidades = _validar_fechas(serv["unidad_precio"], datos.desde, datos.hasta)
    libres = _cupo(sid, datos.desde, datos.hasta)
    if libres is not None and libres < 1:
        raise HTTPException(409, "No quedan lugares para esas fechas")
    pendientes = (
        sb_servicio().table("estadias").select("id", count="exact")
        .eq("prestador_id", pid).eq("usuario_id", usuario["id"]).eq("estado", "pedida").execute().count or 0
    )
    if pendientes >= MAX_PENDIENTES:
        raise HTTPException(409, "Ya tenés varios pedidos esperando respuesta en este lugar")
    precio = float(serv["precio"]) if serv.get("precio") is not None else None
    fila = sb_servicio().table("estadias").insert({
        "prestador_id": pid,
        "servicio_id": sid,
        "mascota_id": mid,
        "usuario_id": usuario["id"],
        "desde": datos.desde.isoformat(),
        "hasta": datos.hasta.isoformat(),
        "unidades": unidades,
        "precio_unitario": precio,
        "precio_total": round(precio * unidades, 2) if precio is not None else None,
        "notas": (datos.notas or "").strip() or None,
    }).execute().data[0]
    negocio = (serv.get("prestador") or {}).get("nombre") or "El lugar"
    quien = usuario.get("nombre") or usuario.get("email") or "Un tutor"
    rango = f"del {_fecha(datos.desde)} al {_fecha(datos.hasta)}"
    avisar_miembros(
        pid, ["titular", "recepcion"], "estadia_pedida_negocio",
        f"Pedido de {serv['nombre'].lower()} para {mascota['nombre']}",
        f"{quien} pidió {serv['nombre'].lower()} para {mascota['nombre']} ({mascota['especie']}) {rango}: "
        f"{unidades} {UNIDAD[serv['unidad_precio']][1 if unidades != 1 else 0]}.",
        {"estadia_id": fila["id"], "link": f"{config().frontend_url}/negocio/{pid}?ver=estadias"},
    )
    avisar_usuario(
        usuario["id"], "estadia_pedida",
        f"Pediste {serv['nombre'].lower()} en {negocio}",
        f"Le pasamos tu pedido para {mascota['nombre']} {rango}. Te avisamos cuando lo confirmen.",
        {"estadia_id": fila["id"], "link": f"{config().frontend_url}/inicio#estadias"},
    )
    return fila


@router.get("/mis-estadias")
def mis_estadias(usuario: dict = Depends(usuario_actual)):
    return (
        sb_servicio().table("estadias")
        .select(f"{CAMPOS}, negocio:prestadores(id, nombre, telefono, direccion, es_prueba)")
        .eq("usuario_id", usuario["id"]).order("desde", desc=True).limit(50).execute().data
    )


def _una(eid: str) -> dict:
    res = sb_servicio().table("estadias").select(CAMPOS).eq("id", eid).limit(1).execute().data
    if not res:
        raise HTTPException(404, "No encontramos esa reserva")
    return res[0]


@router.post("/mis-estadias/{estadia_id}/cancelar")
def cancelar_mia(estadia_id: UUID, usuario: dict = Depends(usuario_actual)):
    est = _una(str(estadia_id))
    if est["usuario_id"] != usuario["id"]:
        raise HTTPException(404, "No encontramos esa reserva")
    if est["estado"] not in ("pedida", "confirmada"):
        raise HTTPException(409, "Esa reserva ya no se puede cancelar")
    if est["estado"] == "confirmada" and date.fromisoformat(est["desde"]) <= _hoy():
        raise HTTPException(409, "La estadía ya empezó: comunicate con el lugar")
    res = (
        sb_servicio().table("estadias").update({"estado": "cancelada", "cancelada_por": "tutor"})
        .eq("id", est["id"]).in_("estado", ["pedida", "confirmada"]).execute().data
    )
    if not res:
        raise HTTPException(409, "Esa reserva ya no se puede cancelar")
    mascota = (est.get("mascota") or {}).get("nombre", "la mascota")
    avisar_miembros(
        est["prestador_id"], ["titular", "recepcion"], "estadia_cancelada_negocio",
        f"Cancelaron la reserva de {mascota}",
        f"El tutor canceló {((est.get('servicio') or {}).get('nombre') or 'la reserva').lower()} de {mascota} "
        f"del {_fecha(est['desde'])} al {_fecha(est['hasta'])}. El lugar quedó libre.",
        {"estadia_id": est["id"], "link": f"{config().frontend_url}/negocio/{est['prestador_id']}?ver=estadias"},
    )
    return _una(est["id"])


@router.get("/prestadores/{prestador_id}/estadias")
def del_negocio(
    prestador_id: UUID,
    vista: Literal["activas", "historial"] = "activas",
    usuario: dict = Depends(usuario_actual),
):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, TODOS_LOS_ROLES)
    q = (
        sb_servicio().table("estadias")
        .select(f"{CAMPOS}, tutor:usuarios(nombre, email, telefono)")
        .eq("prestador_id", pid)
    )
    if vista == "activas":
        q = q.in_("estado", ["pedida", "confirmada"]).order("desde")
    else:
        q = q.in_("estado", ["rechazada", "cancelada", "finalizada"]).order("desde", desc=True)
    return q.limit(200).execute().data


class Respuesta(BaseModel):
    estado: Literal["confirmada", "rechazada", "finalizada", "cancelada"]
    respuesta: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def limpiar(self):
        self.respuesta = (self.respuesta or "").strip() or None
        return self


PERMITIDOS = {
    "pedida": {"confirmada", "rechazada"},
    "confirmada": {"finalizada", "cancelada"},
}
TEXTOS = {
    "confirmada": ("{negocio} confirmó la reserva de {mascota}", "Está confirmada la reserva de {mascota} del {desde} al {hasta}."),
    "rechazada": ("{negocio} no puede recibir a {mascota}", "No pueden tomar la reserva de {mascota} del {desde} al {hasta}."),
    "cancelada": ("{negocio} canceló la reserva de {mascota}", "Cancelaron la reserva de {mascota} del {desde} al {hasta}."),
    "finalizada": ("Terminó la estadía de {mascota}", "{negocio} marcó como terminada la estadía de {mascota}. ¡Gracias por usar Vete!"),
}


@router.post("/prestadores/{prestador_id}/estadias/{estadia_id}")
def responder(prestador_id: UUID, estadia_id: UUID, datos: Respuesta, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, GESTIONAN)
    est = _una(str(estadia_id))
    if est["prestador_id"] != pid:
        raise HTTPException(404, "Esa reserva no es de este negocio")
    if datos.estado not in PERMITIDOS.get(est["estado"], set()):
        raise HTTPException(409, "Ese cambio no es posible ahora")
    if datos.estado == "finalizada" and date.fromisoformat(est["desde"]) > _hoy():
        raise HTTPException(409, "Todavía no empezó: si no va a venir, cancelala")
    if datos.estado == "confirmada":
        try:
            ok = sb_servicio().rpc("confirmar_estadia", {"p_estadia": est["id"], "p_respuesta": datos.respuesta}).execute().data
        except Exception as e:
            error = _error_vete(e)
            if error:
                raise error
            raise
        if not ok:
            raise HTTPException(409, "La reserva cambió mientras tanto. Recargá la lista")
    else:
        cambios = {"estado": datos.estado, "respuesta": datos.respuesta or est.get("respuesta")}
        if datos.estado == "cancelada":
            cambios["cancelada_por"] = "negocio"
        res = (
            sb_servicio().table("estadias").update(cambios)
            .eq("id", est["id"]).eq("estado", est["estado"]).execute().data
        )
        if not res:
            raise HTTPException(409, "La reserva cambió mientras tanto. Recargá la lista")
    if est.get("usuario_id"):
        negocio = sb_servicio().table("prestadores").select("nombre").eq("id", pid).limit(1).execute().data[0]["nombre"]
        valores = {
            "negocio": negocio, "mascota": (est.get("mascota") or {}).get("nombre", "tu mascota"),
            "desde": _fecha(est["desde"]), "hasta": _fecha(est["hasta"]),
        }
        asunto, cuerpo = TEXTOS[datos.estado]
        if datos.respuesta:
            cuerpo += f" Mensaje: {datos.respuesta}"
        avisar_usuario(
            est["usuario_id"], f"estadia_{datos.estado}",
            asunto.format(**valores), cuerpo.format(**valores),
            {"estadia_id": est["id"], "link": f"{config().frontend_url}/inicio#estadias"},
        )
    return _una(est["id"])


TAMANOS = Literal["chico", "mediano", "grande"]
ESPECIES = Literal["perro", "gato", "ave", "conejo", "roedor", "reptil", "otro"]


class PerfilCuidador(BaseModel):
    especies_aceptadas: list[ESPECIES] = Field(default_factory=list, max_length=7)
    tamanos_aceptados: list[TAMANOS] = Field(default_factory=list, max_length=3)
    a_domicilio: bool = False
    zona_km: float | None = Field(default=None, ge=0.5, le=100)


@router.put("/prestadores/{prestador_id}/cuidador-config")
def perfil_cuidador(prestador_id: UUID, datos: PerfilCuidador, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, {"titular"})
    if datos.a_domicilio and not datos.zona_km:
        raise HTTPException(422, "Indicá hasta cuántos km vas a domicilio")
    fila = {
        "especies_aceptadas": sorted(set(datos.especies_aceptadas)),
        "tamanos_aceptados": [t for t in ("chico", "mediano", "grande") if t in datos.tamanos_aceptados],
        "a_domicilio": datos.a_domicilio,
        "zona_km": datos.zona_km if datos.a_domicilio else None,
    }
    sb_servicio().table("prestadores").update(fila).eq("id", pid).execute()
    return sb_servicio().table("prestadores_vista").select(", ".join(fila.keys())).eq("id", pid).limit(1).execute().data[0]
