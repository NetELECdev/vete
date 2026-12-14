from datetime import date, datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field, model_validator

from archivos import con_foto, links_firmados
from avisos import ZONA
from deps import Limitador, limitar_publico, usuario_actual
from routers.mascotas import _mi_vinculo
from supabase_cliente import sb_servicio

router = APIRouter(tags=["memoriales"])

limitar_velas = Limitador(30, 3600, "Ya encendiste muchas velas. Gracias")
POR_PAGINA = 24


def _estado(mid: str) -> dict:
    sb = sb_servicio()
    m = sb.table("mascotas").select("fallecida_en").eq("id", mid).limit(1).execute().data
    mem = sb.table("memoriales").select("mensaje, publico, velas, creado_en").eq("mascota_id", mid).limit(1).execute().data
    return {"fallecida_en": (m[0] if m else {}).get("fallecida_en"), "memorial": mem[0] if mem else None}


@router.get("/mis-mascotas-en-memoria")
def en_memoria(usuario: dict = Depends(usuario_actual)):
    filas = (
        sb_servicio().table("mascota_tutores")
        .select("rol, mascota:mascotas(id, nombre, especie, fallecida_en, foto_url)")
        .eq("usuario_id", usuario["id"]).eq("estado", "activo").execute().data
    )
    mascotas = [{**f["mascota"], "mi_rol": f["rol"]} for f in filas if f.get("mascota") and f["mascota"].get("fallecida_en")]
    return con_foto(sorted(mascotas, key=lambda m: m["fallecida_en"], reverse=True))


@router.get("/mis-mascotas/{mascota_id}/memorial")
def ver(mascota_id: UUID, usuario: dict = Depends(usuario_actual)):
    mid = str(mascota_id)
    _mi_vinculo(usuario["id"], mid)
    return _estado(mid)


class Despedida(BaseModel):
    fallecida_en: date
    mensaje: str | None = Field(default=None, max_length=1000)
    publico: bool = False

    @model_validator(mode="after")
    def validar(self):
        self.mensaje = (self.mensaje or "").strip() or None
        if self.fallecida_en > datetime.now(ZONA).date():
            raise ValueError("La fecha no puede ser futura")
        return self


def _titular(usuario_id: str, mid: str) -> None:
    if _mi_vinculo(usuario_id, mid)["rol"] != "titular":
        raise HTTPException(403, "Solo quien figura como titular puede hacer esto")


def _apagar_recordatorios(mid: str) -> None:
    sb = sb_servicio()
    sb.table("cuidados").update({"activo": False}).eq("mascota_id", mid).eq("activo", True).execute()
    sb.table("placas").update({"activa": False}).eq("mascota_id", mid).execute()
    sb.table("perdidas").update({"estado": "resuelta", "resuelta_en": datetime.now(timezone.utc).isoformat()}).eq("mascota_id", mid).eq("estado", "activa").execute()
    ids = [p["id"] for p in sb.table("preventivos").select("id").eq("mascota_id", mid).limit(500).execute().data]
    if ids:
        (
            sb.table("notificaciones").update({"estado": "cancelada"})
            .eq("estado", "pendiente").eq("tipo", "preventivo_proximo").in_("datos->>preventivo_id", ids).execute()
        )


@router.put("/mis-mascotas/{mascota_id}/memorial")
def despedir(mascota_id: UUID, datos: Despedida, usuario: dict = Depends(usuario_actual)):
    mid = str(mascota_id)
    _titular(usuario["id"], mid)
    sb = sb_servicio()
    antes = _estado(mid)
    sb.table("mascotas").update({"fallecida_en": datos.fallecida_en.isoformat()}).eq("id", mid).execute()
    sb.table("memoriales").upsert(
        {"mascota_id": mid, "mensaje": datos.mensaje, "publico": datos.publico, "creado_por": usuario["id"]},
        on_conflict="mascota_id",
    ).execute()
    if not antes["fallecida_en"]:
        _apagar_recordatorios(mid)
    return _estado(mid)


@router.delete("/mis-mascotas/{mascota_id}/memorial")
def deshacer(mascota_id: UUID, usuario: dict = Depends(usuario_actual)):
    mid = str(mascota_id)
    _titular(usuario["id"], mid)
    sb = sb_servicio()
    sb.table("memoriales").delete().eq("mascota_id", mid).execute()
    sb.table("mascotas").update({"fallecida_en": None}).eq("id", mid).execute()
    return _estado(mid)


@router.get("/publico/memoriales", dependencies=[Depends(limitar_publico)])
def lista_publica(response: Response, pagina: int = Query(default=1, ge=1, le=50)):
    desde = (pagina - 1) * POR_PAGINA
    filas = (
        sb_servicio().table("memoriales")
        .select("mascota_id, mensaje, velas, creado_en, mascota:mascotas(nombre, especie, raza, foto_url, fecha_nacimiento, fallecida_en)")
        .eq("publico", True).order("creado_en", desc=True).range(desde, desde + POR_PAGINA).execute().data
    )
    filas = [f for f in filas if (f.get("mascota") or {}).get("fallecida_en")]
    links = links_firmados([f["mascota"].get("foto_url") for f in filas])
    items = []
    for f in filas[:POR_PAGINA]:
        m = f["mascota"]
        items.append({
            "id": f["mascota_id"],
            "nombre": m["nombre"],
            "especie": m["especie"],
            "raza": m.get("raza"),
            "foto": links.get(m.get("foto_url") or ""),
            "nacio": (m.get("fecha_nacimiento") or "")[:4] or None,
            "fallecida_en": m["fallecida_en"],
            "mensaje": f.get("mensaje"),
            "velas": f["velas"],
        })
    response.headers["Cache-Control"] = "public, max-age=60"
    return {"items": items, "pagina": pagina, "hay_mas": len(filas) > POR_PAGINA}


@router.post("/publico/memoriales/{mascota_id}/vela", dependencies=[Depends(limitar_velas)])
def vela(mascota_id: UUID):
    velas = sb_servicio().rpc("encender_vela", {"p_mascota": str(mascota_id)}).execute().data
    if velas is None:
        raise HTTPException(404, "No encontramos ese recuerdo")
    return {"velas": velas}
