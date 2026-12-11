import re
from datetime import datetime
from zoneinfo import ZoneInfo
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, model_validator

from avisos import avisar_miembros, avisar_usuario
from config import config
from deps import TODOS_LOS_ROLES, Limitador, exigir_rol, usuario_actual
from routers.productos import precio_vigente
from supabase_cliente import sb_servicio

router = APIRouter(tags=["pedidos"])

limitar_compras = Limitador(15, 3600, "Hiciste muchos pedidos seguidos. Probá más tarde")
GESTIONAN = {"titular", "recepcion"}
CAMPOS = (
    "id, numero, prestador_id, usuario_id, estado, entrega, direccion, telefono, nota, subtotal, envio_costo, total, "
    "cancelado_por, motivo_cancelacion, creado_en, actualizado_en, "
    "cupon_codigo, descuento_cupon, puntos_usados, descuento_puntos, puntos_ganados, "
    "items:pedido_items(id, producto_id, nombre, marca, precio_unitario, cantidad, subtotal)"
)
ACTIVOS = ["nuevo", "confirmado", "listo", "enviado"]
CERRADOS = ["entregado", "cancelado"]

SIGUIENTES = {
    ("nuevo", "retiro"): {"confirmado", "cancelado"},
    ("nuevo", "envio"): {"confirmado", "cancelado"},
    ("confirmado", "retiro"): {"listo", "cancelado"},
    ("confirmado", "envio"): {"enviado", "cancelado"},
    ("listo", "retiro"): {"entregado", "cancelado"},
    ("enviado", "envio"): {"entregado"},
}

TEXTO_ESTADO = {
    "confirmado": ("Tu pedido #{n} fue confirmado", "{negocio} confirmó tu pedido #{n} y lo está preparando."),
    "listo": ("Tu pedido #{n} está listo para retirar", "Ya podés pasar a retirar tu pedido #{n} por {negocio}{dir}."),
    "enviado": ("Tu pedido #{n} va en camino", "{negocio} despachó tu pedido #{n}."),
    "entregado": ("Tu pedido #{n} fue entregado", "{negocio} marcó tu pedido #{n} como entregado. ¡Gracias por comprar!"),
    "cancelado": ("Tu pedido #{n} fue cancelado", "{negocio} canceló tu pedido #{n}.{motivo}"),
}


def _plata(n: float) -> str:
    return "$" + f"{round(float(n)):,}".replace(",", ".")


def _error_vete(e: Exception) -> HTTPException | None:
    m = re.search(r"VETE:([^\"'\n}]+)", str(e))
    return HTTPException(409, m.group(1).strip()) if m else None


class ItemPedido(BaseModel):
    producto_id: UUID
    cantidad: int = Field(ge=1, le=99)


class NuevoPedido(BaseModel):
    prestador_id: UUID
    items: list[ItemPedido] = Field(min_length=1, max_length=40)
    entrega: Literal["retiro", "envio"]
    direccion: str | None = Field(default=None, max_length=200)
    telefono: str | None = Field(default=None, max_length=30)
    nota: str | None = Field(default=None, max_length=500)
    total_esperado: float | None = Field(default=None, ge=0)
    cupon: str | None = Field(default=None, max_length=20)
    puntos: int = Field(default=0, ge=0, le=10_000_000)

    @model_validator(mode="after")
    def revisar(self):
        self.direccion = (self.direccion or "").strip() or None
        self.telefono = (self.telefono or "").strip() or None
        self.nota = (self.nota or "").strip() or None
        if self.entrega == "envio" and not self.direccion:
            raise ValueError("Para el envío falta la dirección")
        if self.entrega == "envio" and not self.telefono:
            raise ValueError("Para el envío falta un teléfono de contacto")
        return self


def _negocio(pid: str) -> dict:
    res = sb_servicio().table("prestadores").select("id, nombre, direccion").eq("id", pid).limit(1).execute().data
    return res[0] if res else {"id": pid, "nombre": "El comercio", "direccion": None}


def _uno(pedido_id: str) -> dict:
    res = sb_servicio().table("pedidos").select(CAMPOS).eq("id", pedido_id).limit(1).execute().data
    if not res:
        raise HTTPException(404, "No encontramos ese pedido")
    return res[0]


def _resumen(p: dict) -> str:
    partes = [f"{i['cantidad']} x {i['nombre']}" for i in p.get("items") or []]
    return ", ".join(partes)[:400]


@router.post("/pedidos", status_code=201, dependencies=[Depends(limitar_compras)])
def hacer_pedido(datos: NuevoPedido, usuario: dict = Depends(usuario_actual)):
    pid = str(datos.prestador_id)
    try:
        pedido_id = sb_servicio().rpc("crear_pedido", {
            "p_usuario": usuario["id"],
            "p_prestador": pid,
            "p_items": [{"producto_id": str(i.producto_id), "cantidad": i.cantidad} for i in datos.items],
            "p_entrega": datos.entrega,
            "p_direccion": datos.direccion if datos.entrega == "envio" else None,
            "p_telefono": datos.telefono,
            "p_nota": datos.nota,
            "p_total_esperado": datos.total_esperado,
            "p_cupon": (datos.cupon or "").strip().upper() or None,
            "p_puntos": datos.puntos,
        }).execute().data
    except Exception as e:
        error = _error_vete(e)
        if error:
            raise error
        raise
    pedido = _uno(str(pedido_id))
    negocio = _negocio(pid)
    n = pedido["numero"]
    entrega = "para retirar en el local" if pedido["entrega"] == "retiro" else f"con envío a {pedido['direccion']}"
    quien = usuario.get("nombre") or usuario.get("email") or "Un cliente"
    avisar_miembros(
        pid, ["titular", "recepcion"], "pedido_nuevo_negocio",
        f"Pedido nuevo #{n}",
        f"{quien} hizo un pedido de {_plata(pedido['total'])} {entrega}: {_resumen(pedido)}.",
        {"pedido_id": pedido["id"], "link": f"{config().frontend_url}/negocio/{pid}?ver=pedidos"},
    )
    avisar_usuario(
        usuario["id"], "pedido_recibido",
        f"Recibimos tu pedido #{n}",
        f"Le pasamos tu pedido de {_plata(pedido['total'])} a {negocio['nombre']} ({entrega}). Te avisamos cuando lo confirme.",
        {"pedido_id": pedido["id"], "link": f"{config().frontend_url}/inicio#pedidos"},
    )
    return {**pedido, "negocio": {"id": negocio["id"], "nombre": negocio["nombre"]}}


@router.get("/mis-pedidos")
def mis_pedidos(usuario: dict = Depends(usuario_actual)):
    filas = (
        sb_servicio().table("pedidos")
        .select(f"{CAMPOS}, negocio:prestadores(id, nombre, telefono, direccion, es_prueba)")
        .eq("usuario_id", usuario["id"]).order("creado_en", desc=True).limit(50).execute().data
    )
    return filas


class Cancelacion(BaseModel):
    motivo: str | None = Field(default=None, max_length=300)
    medio_pago: Literal["efectivo", "debito", "credito", "transferencia", "mercadopago", "otro"] = "efectivo"


@router.post("/mis-pedidos/{pedido_id}/cancelar")
def cancelar_mio(pedido_id: UUID, datos: Cancelacion, usuario: dict = Depends(usuario_actual)):
    pedido = _uno(str(pedido_id))
    if pedido["usuario_id"] != usuario["id"]:
        raise HTTPException(404, "No encontramos ese pedido")
    if pedido["estado"] != "nuevo":
        raise HTTPException(409, "El comercio ya lo confirmó: para cancelarlo comunicate con ellos")
    motivo = (datos.motivo or "").strip() or None
    ok = sb_servicio().rpc("cancelar_pedido", {"p_pedido": pedido["id"], "p_por": "cliente", "p_motivo": motivo}).execute().data
    if not ok:
        raise HTTPException(409, "No se pudo cancelar el pedido")
    avisar_miembros(
        pedido["prestador_id"], ["titular", "recepcion"], "pedido_cancelado_negocio",
        f"Cancelaron el pedido #{pedido['numero']}",
        f"El cliente canceló el pedido #{pedido['numero']}." + (f" Motivo: {motivo}" if motivo else ""),
        {"pedido_id": pedido["id"], "link": f"{config().frontend_url}/negocio/{pedido['prestador_id']}?ver=pedidos"},
    )
    return _uno(pedido["id"])


@router.get("/prestadores/{prestador_id}/pedidos")
def pedidos_del_negocio(
    prestador_id: UUID,
    vista: Literal["activos", "cerrados"] = "activos",
    usuario: dict = Depends(usuario_actual),
):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, TODOS_LOS_ROLES)
    filas = (
        sb_servicio().table("pedidos")
        .select(f"{CAMPOS}, cliente:usuarios(nombre, email, telefono)")
        .eq("prestador_id", pid).in_("estado", ACTIVOS if vista == "activos" else CERRADOS)
        .order("creado_en", desc=vista == "cerrados").limit(100).execute().data
    )
    return filas


class CambioEstado(BaseModel):
    estado: Literal["confirmado", "listo", "enviado", "entregado", "cancelado"]
    motivo: str | None = Field(default=None, max_length=300)


@router.post("/prestadores/{prestador_id}/pedidos/{pedido_id}/estado")
def cambiar_estado(prestador_id: UUID, pedido_id: UUID, datos: CambioEstado, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, GESTIONAN)
    pedido = _uno(str(pedido_id))
    if pedido["prestador_id"] != pid:
        raise HTTPException(404, "Ese pedido no es de este negocio")
    permitidos = SIGUIENTES.get((pedido["estado"], pedido["entrega"]), set())
    if datos.estado not in permitidos:
        raise HTTPException(409, "Ese cambio de estado no es posible ahora")
    motivo = (datos.motivo or "").strip() or None
    if datos.estado == "cancelado":
        ok = sb_servicio().rpc("cancelar_pedido", {"p_pedido": pedido["id"], "p_por": "negocio", "p_motivo": motivo}).execute().data
        if not ok:
            raise HTTPException(409, "No se pudo cancelar el pedido")
    else:
        res = (
            sb_servicio().table("pedidos").update({"estado": datos.estado})
            .eq("id", pedido["id"]).eq("estado", pedido["estado"]).execute().data
        )
        if not res:
            raise HTTPException(409, "El pedido cambió mientras tanto. Recargá la lista")
    puntos = 0
    if datos.estado == "entregado":
        puntos = sb_servicio().rpc("acreditar_puntos", {"p_pedido": pedido["id"]}).execute().data or 0
        sb_servicio().rpc("cobrar_pedido", {"p_pedido": pedido["id"], "p_usuario": usuario["id"], "p_medio": datos.medio_pago}).execute()
    if pedido.get("usuario_id"):
        negocio = _negocio(pid)
        asunto, cuerpo = TEXTO_ESTADO[datos.estado]
        if puntos:
            cuerpo += f" Sumaste {puntos} puntos en {{negocio}}."
        dir_ = f" ({negocio['direccion']})" if negocio.get("direccion") else ""
        avisar_usuario(
            pedido["usuario_id"], f"pedido_{datos.estado}",
            asunto.format(n=pedido["numero"]),
            cuerpo.format(n=pedido["numero"], negocio=negocio["nombre"], dir=dir_, motivo=f" Motivo: {motivo}" if motivo else ""),
            {"pedido_id": pedido["id"], "link": f"{config().frontend_url}/inicio#pedidos"},
        )
    return _uno(pedido["id"])


class ConfigPedidos(BaseModel):
    pedidos_online: bool = False
    retiro_en_local: bool = True
    envio_a_domicilio: bool = False
    envio_costo: float = Field(default=0, ge=0, le=10_000_000)
    envio_gratis_desde: float | None = Field(default=None, gt=0, le=100_000_000)
    envio_zona: str | None = Field(default=None, max_length=200)
    pedido_minimo: float = Field(default=0, ge=0, le=100_000_000)


@router.put("/prestadores/{prestador_id}/pedidos-config")
def configurar_pedidos(prestador_id: UUID, datos: ConfigPedidos, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, {"titular"})
    if datos.pedidos_online and not (datos.retiro_en_local or datos.envio_a_domicilio):
        raise HTTPException(400, "Elegí al menos una forma de entrega: retiro o envío")
    fila = datos.model_dump()
    fila["envio_zona"] = (fila["envio_zona"] or "").strip() or None
    sb_servicio().table("prestadores").update(fila).eq("id", pid).execute()
    return sb_servicio().table("prestadores_vista").select(", ".join(fila.keys())).eq("id", pid).limit(1).execute().data[0]


class Cotizacion(BaseModel):
    prestador_id: UUID
    items: list[ItemPedido] = Field(min_length=1, max_length=40)
    entrega: Literal["retiro", "envio"] = "retiro"
    cupon: str | None = Field(default=None, max_length=20)
    puntos: int = Field(default=0, ge=0, le=10_000_000)


@router.post("/pedidos/cotizar")
def cotizar(datos: Cotizacion, usuario: dict = Depends(usuario_actual)):
    pid = str(datos.prestador_id)
    neg = (
        sb_servicio().table("prestadores")
        .select("id, estado, pedidos_online, envio_costo, envio_gratis_desde, puntos_activo, valor_punto, puntos_minimo_canje, puntos_por_mil")
        .eq("id", pid).limit(1).execute().data
    )
    if not neg or neg[0]["estado"] != "aprobado" or not neg[0]["pedidos_online"]:
        raise HTTPException(404, "Este comercio no toma pedidos online")
    neg = neg[0]
    ids = list({str(i.producto_id) for i in datos.items})
    prods = {
        p["id"]: p for p in sb_servicio().table("productos").select("id, precio, precio_oferta, oferta_hasta, activo")
        .eq("prestador_id", pid).in_("id", ids).execute().data
    }
    hoy = datetime.now(ZoneInfo("America/Argentina/Buenos_Aires")).date()
    subtotal = 0.0
    for i in datos.items:
        p = prods.get(str(i.producto_id))
        if not p or not p["activo"]:
            raise HTTPException(409, "Un producto del carrito ya no está disponible")
        subtotal += precio_vigente(p, hoy) * i.cantidad
    envio = 0.0
    if datos.entrega == "envio":
        gratis = neg.get("envio_gratis_desde")
        envio = 0.0 if gratis is not None and subtotal >= float(gratis) else float(neg["envio_costo"])
    try:
        d = sb_servicio().rpc("calcular_descuentos", {
            "p_usuario": usuario["id"], "p_prestador": pid, "p_subtotal": round(subtotal, 2),
            "p_cupon": (datos.cupon or "").strip().upper() or None, "p_puntos": datos.puntos,
        }).execute().data[0]
    except Exception as e:
        error = _error_vete(e)
        if error:
            raise error
        raise
    desc_cupon = float(d["descuento_cupon"] or 0)
    desc_puntos = float(d["descuento_puntos"] or 0)
    return {
        "subtotal": round(subtotal, 2),
        "envio": envio,
        "cupon": {"codigo": d["cupon_codigo"], "descripcion": d["cupon_descripcion"]} if d["cupon_codigo"] else None,
        "descuento_cupon": desc_cupon,
        "puntos_usados": d["puntos_usados"],
        "descuento_puntos": desc_puntos,
        "total": round(subtotal - desc_cupon - desc_puntos + envio, 2),
        "puntos_activo": neg["puntos_activo"],
        "saldo_puntos": d["saldo"],
        "puntos_maximos": d["puntos_maximos"],
        "valor_punto": float(neg["valor_punto"]),
        "puntos_minimo_canje": neg["puntos_minimo_canje"],
    }
