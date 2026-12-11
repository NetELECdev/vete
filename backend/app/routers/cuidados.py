import re
from datetime import date, datetime, timedelta
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator, model_validator

from avisos import ZONA
from cuidados import tomas_del_dia
from deps import TODOS_LOS_ROLES, exigir_rol, usuario_actual
from routers.mascotas import _mi_vinculo
from routers.pacientes import paciente_del_prestador
from supabase_cliente import sb_servicio

router = APIRouter(tags=["cuidados"])

CAMPOS = "id, mascota_id, tipo, nombre, detalle, horarios, cada_dias, desde, hasta, avisar, activo, receta_id, creado_por"
HORA = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


class Cuidado(BaseModel):
    tipo: Literal["medicacion", "comida", "higiene", "otro"]
    nombre: str = Field(min_length=2, max_length=120)
    detalle: str | None = Field(default=None, max_length=300)
    horarios: list[str] = Field(min_length=1, max_length=8)
    cada_dias: int = Field(default=1, ge=1, le=365)
    desde: date | None = None
    hasta: date | None = None
    avisar: bool = True
    receta_id: UUID | None = None

    @field_validator("horarios")
    @classmethod
    def _horas(cls, v: list[str]) -> list[str]:
        if any(not HORA.match(h) for h in v):
            raise ValueError("Las horas van como 08:30")
        return sorted(set(v))

    @model_validator(mode="after")
    def _rango(self):
        if self.desde and self.hasta and self.hasta < self.desde:
            raise ValueError("La fecha de fin no puede ser antes del inicio")
        return self


class Registro(BaseModel):
    programado_para: datetime
    omitido: bool = False
    nota: str | None = Field(default=None, max_length=300)


def _hoy() -> date:
    return datetime.now(ZONA).date()


def _fila(datos: Cuidado) -> dict:
    return {
        "tipo": datos.tipo,
        "nombre": datos.nombre.strip(),
        "detalle": (datos.detalle or "").strip() or None,
        "horarios": datos.horarios,
        "cada_dias": datos.cada_dias,
        "desde": (datos.desde or _hoy()).isoformat(),
        "hasta": datos.hasta.isoformat() if datos.hasta else None,
        "avisar": datos.avisar,
        "receta_id": str(datos.receta_id) if datos.receta_id else None,
    }


def _cuidado(mid: str, cid: str) -> dict:
    res = sb_servicio().table("cuidados").select(CAMPOS).eq("id", cid).eq("mascota_id", mid).limit(1).execute().data
    if not res:
        raise HTTPException(404, "No existe ese cuidado")
    return res[0]


def _tomas_de_hoy(cuidados: list[dict], mascotas: dict[str, dict] | None = None) -> list[dict]:
    hoy = _hoy()
    ids = [c["id"] for c in cuidados]
    registros = {}
    if ids:
        inicio = datetime.combine(hoy, datetime.min.time(), ZONA)
        for r in (
            sb_servicio().table("cuidado_registros").select("id, cuidado_id, programado_para, hecho_en, omitido, hecho_por")
            .in_("cuidado_id", ids).gte("programado_para", inicio.isoformat())
            .lt("programado_para", (inicio + timedelta(days=1)).isoformat()).execute().data
        ):
            registros[(r["cuidado_id"], datetime.fromisoformat(r["programado_para"]).astimezone(ZONA))] = r
    out = []
    for c in cuidados:
        for t in tomas_del_dia(c, hoy):
            r = registros.get((c["id"], t))
            out.append({
                "cuidado_id": c["id"],
                "mascota_id": c["mascota_id"],
                "mascota": (mascotas or {}).get(c["mascota_id"]),
                "tipo": c["tipo"],
                "nombre": c["nombre"],
                "detalle": c.get("detalle"),
                "programado_para": t.isoformat(),
                "hora": f"{t:%H:%M}",
                "registro": r,
            })
    return sorted(out, key=lambda x: x["programado_para"])


def _resumen(mid: str) -> dict:
    sb = sb_servicio()
    hoy = _hoy()
    cuidados = sb.table("cuidados").select(CAMPOS).eq("mascota_id", mid).eq("activo", True).order("creado_en").execute().data
    vigentes = [c for c in cuidados if not c.get("hasta") or c["hasta"] >= hoy.isoformat()]
    terminados = [c for c in cuidados if c not in vigentes]
    desde = datetime.combine(hoy - timedelta(days=14), datetime.min.time(), ZONA)
    registros = (
        sb.table("cuidado_registros")
        .select("id, cuidado_id, programado_para, hecho_en, omitido, nota, quien:usuarios!cuidado_registros_hecho_por_fkey(nombre)")
        .eq("mascota_id", mid).gte("programado_para", desde.isoformat()).order("programado_para", desc=True).limit(300).execute().data
    )
    return {"cuidados": vigentes, "terminados": terminados, "hoy": _tomas_de_hoy(vigentes), "registros": registros}


@router.get("/mis-mascotas/{mascota_id}/cuidados")
def listar(mascota_id: UUID, usuario: dict = Depends(usuario_actual)):
    mid = str(mascota_id)
    _mi_vinculo(usuario["id"], mid)
    return _resumen(mid)


@router.get("/prestadores/{prestador_id}/pacientes/{mascota_id}/cuidados")
def listar_para_negocio(prestador_id: UUID, mascota_id: UUID, usuario: dict = Depends(usuario_actual)):
    pid, mid = str(prestador_id), str(mascota_id)
    exigir_rol(usuario, pid, TODOS_LOS_ROLES)
    paciente_del_prestador(pid, mid)
    return _resumen(mid)


@router.post("/mis-mascotas/{mascota_id}/cuidados", status_code=201)
def crear(mascota_id: UUID, datos: Cuidado, usuario: dict = Depends(usuario_actual)):
    mid = str(mascota_id)
    _mi_vinculo(usuario["id"], mid)
    sb = sb_servicio()
    activos = sb.table("cuidados").select("id", count="exact").eq("mascota_id", mid).eq("activo", True).execute().count or 0
    if activos >= 30:
        raise HTTPException(400, "Hay demasiados cuidados activos. Terminá alguno antes de sumar otro")
    if datos.receta_id and not sb.table("recetas").select("id").eq("id", str(datos.receta_id)).eq("mascota_id", mid).limit(1).execute().data:
        raise HTTPException(400, "Esa receta no es de esta mascota")
    return sb.table("cuidados").insert({**_fila(datos), "mascota_id": mid, "creado_por": usuario["id"]}).execute().data[0]


@router.put("/mis-mascotas/{mascota_id}/cuidados/{cuidado_id}")
def editar(mascota_id: UUID, cuidado_id: UUID, datos: Cuidado, usuario: dict = Depends(usuario_actual)):
    mid, cid = str(mascota_id), str(cuidado_id)
    _mi_vinculo(usuario["id"], mid)
    actual = _cuidado(mid, cid)
    fila = _fila(datos)
    fila["desde"] = datos.desde.isoformat() if datos.desde else actual["desde"]
    fila["receta_id"] = actual.get("receta_id")
    return sb_servicio().table("cuidados").update(fila).eq("id", cid).execute().data[0]


@router.delete("/mis-mascotas/{mascota_id}/cuidados/{cuidado_id}")
def terminar(mascota_id: UUID, cuidado_id: UUID, usuario: dict = Depends(usuario_actual)):
    mid, cid = str(mascota_id), str(cuidado_id)
    _mi_vinculo(usuario["id"], mid)
    _cuidado(mid, cid)
    sb = sb_servicio()
    sb.table("cuidados").update({"activo": False}).eq("id", cid).execute()
    sb.table("notificaciones").update({"estado": "cancelada"}).eq("estado", "pendiente").eq("datos->>cuidado_id", cid).execute()
    return {"ok": True}


@router.post("/mis-mascotas/{mascota_id}/cuidados/{cuidado_id}/registros")
def registrar(mascota_id: UUID, cuidado_id: UUID, datos: Registro, usuario: dict = Depends(usuario_actual)):
    mid, cid = str(mascota_id), str(cuidado_id)
    _mi_vinculo(usuario["id"], mid)
    c = _cuidado(mid, cid)
    t = datos.programado_para if datos.programado_para.tzinfo else datos.programado_para.replace(tzinfo=ZONA)
    t = t.astimezone(ZONA)
    if t.date() < _hoy() - timedelta(days=7) or t not in tomas_del_dia(c, t.date()):
        raise HTTPException(400, "Esa toma no corresponde al plan")
    sb = sb_servicio()
    fila = {
        "cuidado_id": cid,
        "mascota_id": mid,
        "programado_para": t.isoformat(),
        "omitido": datos.omitido,
        "nota": (datos.nota or "").strip() or None,
        "hecho_por": usuario["id"],
        "hecho_en": datetime.now(ZONA).isoformat(),
    }
    res = sb.table("cuidado_registros").upsert(fila, on_conflict="cuidado_id,programado_para").execute().data[0]
    sb.table("notificaciones").update({"estado": "cancelada"}).eq("estado", "pendiente").eq(
        "datos->>clave", f"cuidado:{cid}:{t.isoformat()}"
    ).execute()
    return res


@router.delete("/mis-mascotas/{mascota_id}/cuidados/{cuidado_id}/registros/{registro_id}")
def deshacer(mascota_id: UUID, cuidado_id: UUID, registro_id: UUID, usuario: dict = Depends(usuario_actual)):
    mid, cid = str(mascota_id), str(cuidado_id)
    _mi_vinculo(usuario["id"], mid)
    sb = sb_servicio()
    res = sb.table("cuidado_registros").select("id, hecho_en").eq("id", str(registro_id)).eq("cuidado_id", cid).eq("mascota_id", mid).limit(1).execute().data
    if not res:
        raise HTTPException(404, "No existe ese registro")
    if datetime.fromisoformat(res[0]["hecho_en"]) < datetime.now(ZONA) - timedelta(days=2):
        raise HTTPException(400, "Ese registro ya no se puede deshacer")
    sb.table("cuidado_registros").delete().eq("id", str(registro_id)).execute()
    return {"ok": True}


@router.get("/mis-cuidados/hoy")
def para_hoy(usuario: dict = Depends(usuario_actual)):
    sb = sb_servicio()
    vinculos = (
        sb.table("mascota_tutores").select("mascota:mascotas(id, nombre, fallecida_en)")
        .eq("usuario_id", usuario["id"]).eq("estado", "activo").execute().data
    )
    mascotas = {v["mascota"]["id"]: v["mascota"]["nombre"] for v in vinculos if v.get("mascota") and not v["mascota"].get("fallecida_en")}
    if not mascotas:
        return []
    cuidados = sb.table("cuidados").select(CAMPOS).in_("mascota_id", list(mascotas)).eq("activo", True).execute().data
    return _tomas_de_hoy(cuidados, mascotas)
