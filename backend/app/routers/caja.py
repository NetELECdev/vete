import csv
import io
from collections import defaultdict
from datetime import date, datetime, time, timedelta
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field

from deps import exigir_rol, usuario_actual
from routers.pedidos import _error_vete
from supabase_cliente import sb_servicio

router = APIRouter(prefix="/prestadores/{prestador_id}", tags=["caja"])

ZONA = ZoneInfo("America/Argentina/Buenos_Aires")
OPERAN = {"titular", "recepcion"}
MEDIOS = Literal["efectivo", "debito", "credito", "transferencia", "mercadopago", "otro"]
NOMBRE_MEDIO = {
    "efectivo": "Efectivo", "debito": "Débito", "credito": "Crédito",
    "transferencia": "Transferencia", "mercadopago": "Mercado Pago", "otro": "Otro",
}
CAMPOS_VENTA = (
    "id, numero, caja_id, origen, pedido_id, cliente_nombre, subtotal, descuento, total, medio_pago, estado, "
    "motivo_anulacion, anulada_en, creado_en, "
    "items:venta_items(id, producto_id, servicio_id, descripcion, cantidad, precio_unitario, subtotal), "
    "vendedor:usuarios!ventas_creado_por_fkey(nombre, email)"
)


def _rpc(nombre: str, params: dict):
    try:
        return sb_servicio().rpc(nombre, params).execute().data
    except Exception as e:
        error = _error_vete(e)
        if error:
            raise error
        raise


def _abierta(pid: str) -> dict | None:
    res = (
        sb_servicio().table("caja_sesiones").select("*, quien:usuarios!caja_sesiones_abierta_por_fkey(nombre, email)")
        .eq("prestador_id", pid).is_("cerrada_en", "null").limit(1).execute().data
    )
    return res[0] if res else None


def _resumen(caja: dict) -> dict:
    ventas = (
        sb_servicio().table("ventas").select("total, medio_pago, estado")
        .eq("caja_id", caja["id"]).limit(5000).execute().data
    )
    movs = (
        sb_servicio().table("caja_movimientos").select("id, tipo, monto, detalle, creado_en")
        .eq("caja_id", caja["id"]).order("creado_en").execute().data
    )
    por_medio: dict[str, float] = defaultdict(float)
    cantidad = anuladas = 0
    for v in ventas:
        if v["estado"] == "anulada":
            anuladas += 1
            continue
        cantidad += 1
        por_medio[v["medio_pago"]] += float(v["total"])
    ingresos = sum(float(m["monto"]) for m in movs if m["tipo"] == "ingreso")
    egresos = sum(float(m["monto"]) for m in movs if m["tipo"] == "egreso")
    esperado = float(caja["monto_inicial"]) + por_medio.get("efectivo", 0) + ingresos - egresos
    return {
        "ventas": cantidad,
        "anuladas": anuladas,
        "total": round(sum(por_medio.values()), 2),
        "por_medio": [{"medio": m, "nombre": NOMBRE_MEDIO[m], "total": round(t, 2)} for m, t in sorted(por_medio.items())],
        "ingresos": round(ingresos, 2),
        "egresos": round(egresos, 2),
        "efectivo_esperado": round(esperado, 2),
        "movimientos": movs,
    }


@router.get("/caja")
def ver_caja(prestador_id: UUID, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, OPERAN)
    caja = _abierta(pid)
    if not caja:
        ultima = (
            sb_servicio().table("caja_sesiones").select("id, cerrada_en, monto_contado, efectivo_esperado")
            .eq("prestador_id", pid).not_.is_("cerrada_en", "null").order("cerrada_en", desc=True).limit(1).execute().data
        )
        return {"abierta": None, "ultima": ultima[0] if ultima else None}
    ventas = (
        sb_servicio().table("ventas").select(CAMPOS_VENTA)
        .eq("caja_id", caja["id"]).order("creado_en", desc=True).limit(100).execute().data
    )
    return {"abierta": {**caja, "resumen": _resumen(caja)}, "ventas": ventas}


class Apertura(BaseModel):
    monto_inicial: float = Field(default=0, ge=0, le=100_000_000)


@router.post("/caja/abrir", status_code=201)
def abrir(prestador_id: UUID, datos: Apertura, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, OPERAN)
    if _abierta(pid):
        raise HTTPException(409, "La caja ya está abierta")
    try:
        sb_servicio().table("caja_sesiones").insert({
            "prestador_id": pid, "abierta_por": usuario["id"], "monto_inicial": datos.monto_inicial,
        }).execute()
    except Exception:
        raise HTTPException(409, "La caja ya está abierta")
    return ver_caja(prestador_id, usuario)


class Cierre(BaseModel):
    monto_contado: float = Field(ge=0, le=100_000_000)
    notas: str | None = Field(default=None, max_length=500)


@router.post("/caja/cerrar")
def cerrar(prestador_id: UUID, datos: Cierre, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, OPERAN)
    caja = _abierta(pid)
    if not caja:
        raise HTTPException(409, "No hay una caja abierta")
    resumen = _resumen(caja)
    res = (
        sb_servicio().table("caja_sesiones").update({
            "cerrada_por": usuario["id"],
            "cerrada_en": datetime.now(ZONA).isoformat(),
            "efectivo_esperado": resumen["efectivo_esperado"],
            "monto_contado": datos.monto_contado,
            "notas": (datos.notas or "").strip() or None,
        }).eq("id", caja["id"]).is_("cerrada_en", "null").execute().data
    )
    if not res:
        raise HTTPException(409, "La caja ya se cerró")
    return {
        **resumen,
        "monto_contado": datos.monto_contado,
        "diferencia": round(datos.monto_contado - resumen["efectivo_esperado"], 2),
    }


class Movimiento(BaseModel):
    tipo: Literal["ingreso", "egreso"]
    monto: float = Field(gt=0, le=100_000_000)
    detalle: str = Field(min_length=2, max_length=200)


@router.post("/caja/movimientos", status_code=201)
def movimiento(prestador_id: UUID, datos: Movimiento, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, OPERAN)
    caja = _abierta(pid)
    if not caja:
        raise HTTPException(409, "Primero abrí la caja")
    sb_servicio().table("caja_movimientos").insert({
        "caja_id": caja["id"], "tipo": datos.tipo, "monto": datos.monto,
        "detalle": datos.detalle.strip(), "creado_por": usuario["id"],
    }).execute()
    return _resumen(caja)


@router.get("/caja/sesiones")
def sesiones(prestador_id: UUID, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, OPERAN)
    return (
        sb_servicio().table("caja_sesiones")
        .select("id, abierta_en, cerrada_en, monto_inicial, efectivo_esperado, monto_contado, notas, "
                "quien:usuarios!caja_sesiones_cerrada_por_fkey(nombre, email)")
        .eq("prestador_id", pid).not_.is_("cerrada_en", "null").order("cerrada_en", desc=True).limit(30).execute().data
    )


class ItemVenta(BaseModel):
    producto_id: UUID | None = None
    servicio_id: UUID | None = None
    descripcion: str | None = Field(default=None, max_length=160)
    cantidad: int = Field(ge=1, le=999)
    precio_unitario: float = Field(ge=0, le=100_000_000)


class NuevaVenta(BaseModel):
    items: list[ItemVenta] = Field(min_length=1, max_length=60)
    descuento: float = Field(default=0, ge=0, le=100_000_000)
    medio_pago: MEDIOS
    cliente_nombre: str | None = Field(default=None, max_length=120)


@router.post("/ventas", status_code=201)
def vender(prestador_id: UUID, datos: NuevaVenta, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, OPERAN)
    vid = _rpc("registrar_venta", {
        "p_prestador": pid,
        "p_usuario": usuario["id"],
        "p_items": [i.model_dump(mode="json") for i in datos.items],
        "p_descuento": datos.descuento,
        "p_medio": datos.medio_pago,
        "p_cliente": datos.cliente_nombre,
    })
    return _venta(pid, str(vid))


def _venta(pid: str, vid: str) -> dict:
    res = sb_servicio().table("ventas").select(CAMPOS_VENTA).eq("id", vid).eq("prestador_id", pid).limit(1).execute().data
    if not res:
        raise HTTPException(404, "No encontramos ese comprobante")
    return res[0]


@router.get("/ventas/{venta_id}")
def comprobante(prestador_id: UUID, venta_id: UUID, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, OPERAN)
    venta = _venta(pid, str(venta_id))
    negocio = (
        sb_servicio().table("prestadores").select("nombre, direccion, localidad, provincia, telefono, email, es_prueba")
        .eq("id", pid).limit(1).execute().data[0]
    )
    return {**venta, "negocio": negocio}


class Anulacion(BaseModel):
    motivo: str = Field(min_length=3, max_length=300)


@router.post("/ventas/{venta_id}/anular")
def anular(prestador_id: UUID, venta_id: UUID, datos: Anulacion, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, {"titular"})
    _venta(pid, str(venta_id))
    if not _rpc("anular_venta", {"p_venta": str(venta_id), "p_usuario": usuario["id"], "p_motivo": datos.motivo.strip()}):
        raise HTTPException(409, "Ese comprobante ya estaba anulado")
    return _venta(pid, str(venta_id))


def _rango(desde: date | None, hasta: date | None) -> tuple[date, date]:
    hoy = datetime.now(ZONA).date()
    hasta = hasta or hoy
    desde = desde or hasta.replace(day=1)
    if desde > hasta:
        raise HTTPException(422, "La fecha de inicio es posterior a la de fin")
    if (hasta - desde).days > 366:
        raise HTTPException(422, "El rango puede ser de hasta un año")
    return desde, hasta


def _ventas_entre(pid: str, desde: date, hasta: date) -> list[dict]:
    ini = datetime.combine(desde, time.min, ZONA).isoformat()
    fin = datetime.combine(hasta + timedelta(days=1), time.min, ZONA).isoformat()
    return (
        sb_servicio().table("ventas").select(CAMPOS_VENTA)
        .eq("prestador_id", pid).gte("creado_en", ini).lt("creado_en", fin)
        .order("creado_en", desc=True).limit(5000).execute().data
    )


@router.get("/ventas")
def listar_ventas(
    prestador_id: UUID,
    desde: date | None = None,
    hasta: date | None = None,
    usuario: dict = Depends(usuario_actual),
):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, OPERAN)
    desde, hasta = _rango(desde, hasta)
    ventas = _ventas_entre(pid, desde, hasta)
    por_medio: dict[str, float] = defaultdict(float)
    for v in ventas:
        if v["estado"] == "emitida":
            por_medio[v["medio_pago"]] += float(v["total"])
    return {
        "desde": desde.isoformat(),
        "hasta": hasta.isoformat(),
        "total": round(sum(por_medio.values()), 2),
        "por_medio": [{"medio": m, "nombre": NOMBRE_MEDIO[m], "total": round(t, 2)} for m, t in sorted(por_medio.items())],
        "ventas": ventas[:300],
        "cantidad": len(ventas),
    }


def _dec(n) -> str:
    return f"{float(n):.2f}".replace(".", ",")


@router.get("/ventas-exportar")
def exportar(
    prestador_id: UUID,
    desde: date | None = None,
    hasta: date | None = None,
    usuario: dict = Depends(usuario_actual),
):
    pid = str(prestador_id)
    exigir_rol(usuario, pid, OPERAN)
    desde, hasta = _rango(desde, hasta)
    salida = io.StringIO()
    w = csv.writer(salida, delimiter=";")
    w.writerow(["Número", "Fecha", "Hora", "Origen", "Cliente", "Detalle", "Subtotal", "Descuento", "Total", "Medio de pago", "Estado", "Motivo anulación"])
    for v in reversed(_ventas_entre(pid, desde, hasta)):
        momento = datetime.fromisoformat(v["creado_en"]).astimezone(ZONA)
        detalle = ", ".join(f"{i['cantidad']} x {i['descripcion']}" for i in v.get("items") or [])
        w.writerow([
            v["numero"], momento.strftime("%d/%m/%Y"), momento.strftime("%H:%M"),
            "Pedido online" if v["origen"] == "pedido" else "Mostrador", v.get("cliente_nombre") or "",
            detalle, _dec(v["subtotal"]), _dec(v["descuento"]), _dec(v["total"]),
            NOMBRE_MEDIO.get(v["medio_pago"], v["medio_pago"]), v["estado"], v.get("motivo_anulacion") or "",
        ])
    nombre = f"ventas_{desde.isoformat()}_{hasta.isoformat()}.csv"
    return Response(
        content="﻿" + salida.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{nombre}"'},
    )
