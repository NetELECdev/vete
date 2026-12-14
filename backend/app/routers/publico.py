from datetime import date, datetime
from zoneinfo import ZoneInfo
from typing import Literal
from uuid import UUID

import logging

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from deps import limitar_publico
from disponibilidad import libres_para
from routers.productos import publicar
from routers.resenas import promedios
from supabase_cliente import sb_servicio

router = APIRouter(prefix="/publico", tags=["público"], dependencies=[Depends(limitar_publico)])

TIPOS = Literal[
    "veterinaria", "laboratorio", "especialista", "petshop", "paseador",
    "guarderia", "peluqueria", "adiestrador", "refugio", "otro",
]
POR_PAGINA = 20
log = logging.getLogger("vete.publico")
TIPOS_CUIDADORES = ["paseador", "guarderia"]


def tiempos_respuesta(ids: list[str]) -> dict[str, int]:
    if not ids:
        return {}
    try:
        filas = sb_servicio().rpc("tiempos_respuesta", {"p_ids": ids}).execute().data or []
    except Exception:
        log.exception("No se pudo calcular el tiempo de respuesta")
        return {}
    return {f["prestador_id"]: f["minutos"] for f in filas}


def _cache(response: Response, segundos: int = 60) -> None:
    response.headers["Cache-Control"] = f"public, max-age={segundos}"


@router.get("/prestadores")
def buscar(
    response: Response,
    q: str | None = Query(default=None, max_length=60),
    tipo: TIPOS | Literal["cuidadores"] | None = None,
    lat: float | None = Query(default=None, ge=-90, le=90),
    lng: float | None = Query(default=None, ge=-180, le=180),
    radio_km: float | None = Query(default=None, gt=0, le=500),
    pagina: int = Query(default=1, ge=1, le=50),
):
    texto = q.strip() if q and q.strip() else None
    if (lat is None) != (lng is None):
        raise HTTPException(422, "Faltan coordenadas")
    filas = (
        sb_servicio()
        .rpc(
            "buscar_prestadores_publicos",
            {
                "p_texto": texto,
                "p_tipos": TIPOS_CUIDADORES if tipo == "cuidadores" else ([tipo] if tipo else None),
                "p_lat": lat,
                "p_lng": lng,
                "p_radio_km": radio_km,
                "p_limite": POR_PAGINA + 1,
                "p_desde": (pagina - 1) * POR_PAGINA,
            },
        )
        .execute()
        .data
    )
    _cache(response, 30 if lat is not None else 120)
    items = filas[:POR_PAGINA]
    notas = promedios([f["id"] for f in items])
    demoras = tiempos_respuesta([f["id"] for f in items])
    for f in items:
        f["resenas"] = notas.get(f["id"])
        f["responde_min"] = demoras.get(f["id"])
    return {"items": items, "pagina": pagina, "hay_mas": len(filas) > POR_PAGINA}


@router.get("/prestadores/{prestador_id}")
def ver(prestador_id: UUID, response: Response):
    res = (
        sb_servicio()
        .table("prestadores_vista")
        .select("id, tipo, nombre, descripcion, telefono, email, direccion, localidad, provincia, lat, lng, horario, logo_url, turnos_online, dias_maximos, es_prueba, pedidos_online, retiro_en_local, envio_a_domicilio, envio_costo, envio_gratis_desde, envio_zona, pedido_minimo, puntos_activo, puntos_por_mil, valor_punto, puntos_minimo_canje, especies_aceptadas, tamanos_aceptados, a_domicilio, zona_km")
        .eq("id", str(prestador_id))
        .eq("estado", "aprobado")
        .limit(1)
        .execute()
    )
    if not res.data:
        raise HTTPException(404, "No encontramos ese lugar")
    servicios = (
        sb_servicio()
        .table("servicios")
        .select("id, nombre, descripcion, categoria, duracion_min, precio, modalidad, unidad_precio, capacidad")
        .eq("prestador_id", str(prestador_id))
        .eq("activo", True)
        .order("nombre")
        .execute()
        .data
    )
    productos = (
        sb_servicio().table("productos").select("id", count="exact")
        .eq("prestador_id", str(prestador_id)).eq("activo", True).limit(1).execute().count
    )
    hoy = _hoy().isoformat()
    cupones = [
        {k: c[k] for k in ("codigo", "descripcion", "tipo", "valor", "minimo_compra", "hasta")}
        for c in sb_servicio().table("cupones").select("codigo, descripcion, tipo, valor, minimo_compra, desde, hasta")
        .eq("prestador_id", str(prestador_id)).eq("activo", True).eq("publico", True)
        .order("creado_en", desc=True).limit(50).execute().data
        if (not c["desde"] or c["desde"] <= hoy) and (not c["hasta"] or c["hasta"] >= hoy)
    ][:5]
    _cache(response, 300)
    return {**res.data[0], "servicios": servicios, "cantidad_productos": productos or 0, "cupones": cupones, "resenas": promedios([str(prestador_id)]).get(str(prestador_id)), "responde_min": tiempos_respuesta([str(prestador_id)]).get(str(prestador_id))}


def prestador_para_reservas(prestador_id: str) -> dict:
    res = (
        sb_servicio().table("prestadores_vista")
        .select("id, nombre, horario, estado, turnos_online, anticipacion_horas, dias_maximos")
        .eq("id", prestador_id).limit(1).execute().data
    )
    if not res or res[0]["estado"] != "aprobado" or not res[0]["turnos_online"]:
        raise HTTPException(404, "Este lugar no da turnos online")
    return res[0]


def servicio_para_reservas(prestador_id: str, servicio_id: str) -> dict:
    res = (
        sb_servicio().table("servicios").select("id, nombre, duracion_min")
        .eq("id", servicio_id).eq("prestador_id", prestador_id).eq("activo", True).eq("modalidad", "turno")
        .limit(1).execute().data
    )
    if not res:
        raise HTTPException(404, "Ese servicio no está disponible")
    return res[0]


@router.get("/prestadores/{prestador_id}/disponibilidad")
def disponibilidad(prestador_id: UUID, servicio_id: UUID, fecha: date, response: Response):
    pid = str(prestador_id)
    prestador = prestador_para_reservas(pid)
    servicio = servicio_para_reservas(pid, str(servicio_id))
    libres = libres_para(prestador, servicio, fecha)
    response.headers["Cache-Control"] = "no-store"
    return {"fecha": fecha.isoformat(), "duracion_min": servicio["duracion_min"], "horarios": [t.isoformat() for t, _ in libres]}


CAMPOS_PRODUCTO = (
    "id, nombre, marca, categoria, especie, etapa, presentacion_kg, proteina_pct, grasa_pct, "
    "descripcion, precio, precio_oferta, oferta_hasta, stock"
)
CATEGORIAS = Literal["alimento", "snacks", "higiene", "farmacia", "accesorios", "juguetes", "camas", "otros"]
ESPECIES = Literal["perro", "gato", "ave", "conejo", "roedor", "reptil", "otro"]
ETAPAS = Literal["cachorro", "adulto", "senior", "todas"]


def _hoy() -> date:
    return datetime.now(ZoneInfo("America/Argentina/Buenos_Aires")).date()


def _texto_busqueda(q: str | None) -> str | None:
    if not q or not q.strip():
        return None
    limpio = "".join(c for c in q.strip() if c.isalnum() or c in " -.")
    return limpio[:60] or None


@router.get("/prestadores/{prestador_id}/productos")
def productos_de(
    prestador_id: UUID,
    response: Response,
    categoria: CATEGORIAS | None = None,
    especie: ESPECIES | None = None,
    q: str | None = Query(default=None, max_length=60),
):
    pid = str(prestador_id)
    ok = (
        sb_servicio().table("prestadores").select("id")
        .eq("id", pid).eq("estado", "aprobado").limit(1).execute().data
    )
    if not ok:
        raise HTTPException(404, "No encontramos ese lugar")
    consulta = (
        sb_servicio().table("productos").select(CAMPOS_PRODUCTO)
        .eq("prestador_id", pid).eq("activo", True)
    )
    if categoria:
        consulta = consulta.eq("categoria", categoria)
    if especie:
        consulta = consulta.eq("especie", especie)
    texto = _texto_busqueda(q)
    if texto:
        consulta = consulta.ilike("nombre", f"%{texto}%")
    filas = consulta.order("categoria").order("nombre").limit(500).execute().data
    hoy = _hoy()
    _cache(response, 120)
    return [publicar(p, hoy) for p in filas]


ORDENES = Literal["precio_kg", "proteina", "grasa", "proteina_por_mil"]


@router.get("/alimentos")
def comparar_alimentos(
    response: Response,
    especie: ESPECIES | None = None,
    etapa: ETAPAS | None = None,
    q: str | None = Query(default=None, max_length=60),
    orden: ORDENES = "precio_kg",
    solo_disponibles: bool = True,
    pagina: int = Query(default=1, ge=1, le=20),
):
    consulta = (
        sb_servicio().table("productos")
        .select(f"{CAMPOS_PRODUCTO}, prestador_id, prestadores!inner(id, nombre, localidad, estado, es_prueba)")
        .eq("categoria", "alimento").eq("activo", True).eq("prestadores.estado", "aprobado")
        .not_.is_("presentacion_kg", "null")
    )
    if especie:
        consulta = consulta.eq("especie", especie)
    if etapa:
        consulta = consulta.in_("etapa", [etapa, "todas"])
    texto = _texto_busqueda(q)
    if texto:
        consulta = consulta.or_(f"nombre.ilike.%{texto}%,marca.ilike.%{texto}%")
    filas = consulta.limit(1000).execute().data
    hoy = _hoy()
    items = []
    for p in filas:
        item = publicar(p, hoy)
        if solo_disponibles and not item["disponible"]:
            continue
        negocio = p.get("prestadores") or {}
        item["negocio"] = {
            "id": negocio.get("id"),
            "nombre": negocio.get("nombre"),
            "localidad": negocio.get("localidad"),
            "es_prueba": bool(negocio.get("es_prueba")),
        }
        items.append(item)
    claves = {
        "precio_kg": lambda i: (i["precio_kg"] is None, i["precio_kg"] or 0),
        "proteina": lambda i: (i["proteina_pct"] is None, -(i["proteina_pct"] or 0)),
        "grasa": lambda i: (i["grasa_pct"] is None, i["grasa_pct"] or 0),
        "proteina_por_mil": lambda i: (i["proteina_por_mil"] is None, -(i["proteina_por_mil"] or 0)),
    }
    items.sort(key=claves[orden])
    desde = (pagina - 1) * POR_PAGINA
    _cache(response, 120)
    return {"items": items[desde:desde + POR_PAGINA], "pagina": pagina, "hay_mas": len(items) > desde + POR_PAGINA, "total": len(items)}
