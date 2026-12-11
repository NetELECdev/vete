import csv
import io
from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field

from avisos import ZONA
from deps import usuario_actual
from routers.mascotas import _mi_vinculo
from supabase_cliente import sb_servicio

router = APIRouter(tags=["gastos"])

CATEGORIAS = {
    "veterinaria": "Veterinaria",
    "alimento": "Alimento",
    "medicamentos": "Medicamentos",
    "higiene": "Higiene y peluquería",
    "accesorios": "Accesorios",
    "guarderia": "Guardería",
    "paseos": "Paseos",
    "seguro": "Seguro",
    "otros": "Otros",
}
CAMPOS = "id, mascota_id, categoria, descripcion, monto, moneda, fecha, cargado_por, quien:usuarios!gastos_cargado_por_fkey(nombre)"


class Gasto(BaseModel):
    categoria: Literal["veterinaria", "alimento", "medicamentos", "higiene", "accesorios", "guarderia", "paseos", "seguro", "otros"]
    descripcion: str | None = Field(default=None, max_length=200)
    monto: Decimal = Field(gt=0, lt=Decimal("100000000"), decimal_places=2)
    moneda: Literal["ARS", "USD"] = "ARS"
    fecha: date | None = None
    atencion_id: UUID | None = None


def _hoy() -> date:
    return datetime.now(ZONA).date()


def _fila(d: Gasto) -> dict:
    fecha = d.fecha or _hoy()
    if fecha > _hoy():
        raise HTTPException(400, "La fecha no puede ser futura")
    return {
        "categoria": d.categoria,
        "descripcion": (d.descripcion or "").strip() or None,
        "monto": str(d.monto),
        "moneda": d.moneda,
        "fecha": fecha.isoformat(),
    }


def _rango(desde: date | None, hasta: date | None) -> tuple[date, date]:
    hasta = hasta or _hoy()
    desde = desde or date(hasta.year, 1, 1)
    if desde > hasta:
        raise HTTPException(400, "El rango de fechas no es válido")
    if (hasta - desde).days > 366 * 5:
        raise HTTPException(400, "El rango máximo es de 5 años")
    return desde, hasta


def _gastos(mascotas: list[str], desde: date, hasta: date) -> list[dict]:
    return (
        sb_servicio().table("gastos").select(CAMPOS)
        .in_("mascota_id", mascotas).gte("fecha", desde.isoformat()).lte("fecha", hasta.isoformat())
        .order("fecha", desc=True).limit(5000).execute().data
    )


def _totales(filas: list[dict]) -> dict:
    por_cat: dict[str, dict[str, Decimal]] = {}
    por_mes: dict[str, dict[str, Decimal]] = {}
    total: dict[str, Decimal] = {}
    for g in filas:
        m, mon = Decimal(str(g["monto"])), g["moneda"]
        total[mon] = total.get(mon, Decimal(0)) + m
        por_cat.setdefault(g["categoria"], {}).setdefault(mon, Decimal(0))
        por_cat[g["categoria"]][mon] += m
        mes = g["fecha"][:7]
        por_mes.setdefault(mes, {}).setdefault(mon, Decimal(0))
        por_mes[mes][mon] += m
    num = lambda d: {k: float(v) for k, v in d.items()}
    return {
        "total": num(total),
        "por_categoria": [{"categoria": k, **num(v)} for k, v in sorted(por_cat.items(), key=lambda x: -float(x[1].get("ARS", 0)))],
        "por_mes": [{"mes": k, **num(v)} for k, v in sorted(por_mes.items())],
    }


@router.get("/mis-mascotas/{mascota_id}/gastos")
def listar(mascota_id: UUID, desde: date | None = Query(default=None), hasta: date | None = Query(default=None), usuario: dict = Depends(usuario_actual)):
    mid = str(mascota_id)
    _mi_vinculo(usuario["id"], mid)
    d, h = _rango(desde, hasta)
    filas = _gastos([mid], d, h)
    for g in filas:
        g["mio"] = g.pop("cargado_por", None) == usuario["id"]
    return {"desde": d.isoformat(), "hasta": h.isoformat(), "gastos": filas, **_totales(filas)}


@router.post("/mis-mascotas/{mascota_id}/gastos", status_code=201)
def crear(mascota_id: UUID, datos: Gasto, usuario: dict = Depends(usuario_actual)):
    mid = str(mascota_id)
    _mi_vinculo(usuario["id"], mid)
    fila = _fila(datos)
    if datos.atencion_id:
        aid = str(datos.atencion_id)
        if not sb_servicio().table("atenciones").select("id").eq("id", aid).eq("mascota_id", mid).limit(1).execute().data:
            raise HTTPException(400, "Esa atención no es de esta mascota")
        fila["atencion_id"] = aid
    return sb_servicio().table("gastos").insert({**fila, "mascota_id": mid, "cargado_por": usuario["id"]}).execute().data[0]


def _propio(mid: str, gid: str, usuario: dict) -> None:
    rol = _mi_vinculo(usuario["id"], mid)["rol"]
    res = sb_servicio().table("gastos").select("cargado_por").eq("id", gid).eq("mascota_id", mid).limit(1).execute().data
    if not res:
        raise HTTPException(404, "No existe ese gasto")
    if res[0]["cargado_por"] != usuario["id"] and rol != "titular":
        raise HTTPException(403, "Solo quien lo cargó o el titular pueden cambiarlo")


@router.put("/mis-mascotas/{mascota_id}/gastos/{gasto_id}")
def editar(mascota_id: UUID, gasto_id: UUID, datos: Gasto, usuario: dict = Depends(usuario_actual)):
    mid, gid = str(mascota_id), str(gasto_id)
    _propio(mid, gid, usuario)
    return sb_servicio().table("gastos").update(_fila(datos)).eq("id", gid).execute().data[0]


@router.delete("/mis-mascotas/{mascota_id}/gastos/{gasto_id}")
def borrar(mascota_id: UUID, gasto_id: UUID, usuario: dict = Depends(usuario_actual)):
    mid, gid = str(mascota_id), str(gasto_id)
    _propio(mid, gid, usuario)
    sb_servicio().table("gastos").delete().eq("id", gid).execute()
    return {"ok": True}


def _celda(v: str) -> str:
    return "'" + v if v and v[0] in "=+-@\t\r" else v


@router.get("/mis-gastos/exportar")
def exportar(
    mascota_id: UUID | None = Query(default=None),
    desde: date | None = Query(default=None),
    hasta: date | None = Query(default=None),
    usuario: dict = Depends(usuario_actual),
):
    sb = sb_servicio()
    vinculos = (
        sb.table("mascota_tutores").select("mascota:mascotas(id, nombre)")
        .eq("usuario_id", usuario["id"]).eq("estado", "activo").execute().data
    )
    nombres = {v["mascota"]["id"]: v["mascota"]["nombre"] for v in vinculos if v.get("mascota")}
    if mascota_id:
        if str(mascota_id) not in nombres:
            raise HTTPException(404, "No encontramos esa mascota entre las tuyas")
        nombres = {str(mascota_id): nombres[str(mascota_id)]}
    d, h = _rango(desde, hasta)
    filas = _gastos(list(nombres), d, h) if nombres else []
    salida = io.StringIO()
    w = csv.writer(salida, delimiter=";", lineterminator="\r\n")
    w.writerow(["Fecha", "Mascota", "Categoría", "Descripción", "Monto", "Moneda", "Cargado por"])
    for g in sorted(filas, key=lambda x: x["fecha"]):
        f = date.fromisoformat(g["fecha"])
        w.writerow([
            f.strftime("%d/%m/%Y"),
            _celda(nombres.get(g["mascota_id"], "")),
            CATEGORIAS.get(g["categoria"], g["categoria"]),
            _celda(g.get("descripcion") or ""),
            f"{Decimal(str(g['monto'])):.2f}".replace(".", ","),
            g["moneda"],
            _celda((g.get("quien") or {}).get("nombre") or ""),
        ])
    nombre = f"vete-gastos-{d.isoformat()}-a-{h.isoformat()}.csv"
    return Response(
        content="﻿" + salida.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{nombre}"'},
    )
