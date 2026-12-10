from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from deps import limitar_publico
from supabase_cliente import sb_servicio

router = APIRouter(prefix="/publico", tags=["público"], dependencies=[Depends(limitar_publico)])

TIPOS = Literal[
    "veterinaria", "laboratorio", "especialista", "petshop", "paseador",
    "guarderia", "peluqueria", "adiestrador", "refugio", "otro",
]
POR_PAGINA = 20


def _cache(response: Response, segundos: int = 60) -> None:
    response.headers["Cache-Control"] = f"public, max-age={segundos}"


@router.get("/prestadores")
def buscar(
    response: Response,
    q: str | None = Query(default=None, max_length=60),
    tipo: TIPOS | None = None,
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
                "p_tipo": tipo,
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
    return {"items": filas[:POR_PAGINA], "pagina": pagina, "hay_mas": len(filas) > POR_PAGINA}


@router.get("/prestadores/{prestador_id}")
def ver(prestador_id: UUID, response: Response):
    res = (
        sb_servicio()
        .table("prestadores_vista")
        .select("id, tipo, nombre, descripcion, telefono, email, direccion, localidad, provincia, lat, lng, horario, logo_url")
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
        .select("id, nombre, descripcion, categoria, duracion_min, precio")
        .eq("prestador_id", str(prestador_id))
        .eq("activo", True)
        .order("nombre")
        .execute()
        .data
    )
    _cache(response, 300)
    return {**res.data[0], "servicios": servicios}
