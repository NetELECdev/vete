from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field

from disponibilidad import validar_horario
import modulos as mod
from deps import Limitador, rol_en_prestador, solo_admin, usuario_actual
from supabase_cliente import sb_servicio

router = APIRouter(tags=["prestadores"])

limitar_altas = Limitador(5, 3600, "Ya enviaste varias altas. Probá más tarde")

TIPOS = Literal[
    "veterinaria", "laboratorio", "especialista", "petshop", "paseador",
    "guarderia", "peluqueria", "adiestrador", "refugio", "otro",
]


class DatosPrestador(BaseModel):
    tipo: TIPOS = "veterinaria"
    nombre: str = Field(min_length=2, max_length=120)
    descripcion: str | None = Field(default=None, max_length=1000)
    telefono: str | None = Field(default=None, max_length=40)
    email: EmailStr | None = None
    direccion: str | None = Field(default=None, max_length=200)
    localidad: str | None = Field(default=None, max_length=100)
    provincia: str | None = Field(default=None, max_length=100)
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)


def _fila(d: DatosPrestador) -> dict:
    fila = d.model_dump(exclude={"lat", "lng"})
    fila["nombre"] = fila["nombre"].strip()
    if d.lat is not None and d.lng is not None:
        fila["ubicacion"] = f"SRID=4326;POINT({d.lng} {d.lat})"
    return fila


def _uno(prestador_id: str) -> dict:
    sb = sb_servicio()
    res = sb.table("prestadores_vista").select("*").eq("id", prestador_id).limit(1).execute()
    if not res.data:
        raise HTTPException(404, "No existe ese prestador")
    fila = res.data[0]
    try:
        extra = sb.table("prestadores").select("modulos").eq("id", prestador_id).limit(1).execute().data
    except Exception:  # todavía no se corrió el SQL 42
        extra = []
    elegidos = (extra[0].get("modulos") if extra else None) or []
    return {
        **fila,
        "modulos": [m for m in elegidos if m in mod.opcionales(fila["tipo"])],
        "modulos_opcionales": list(mod.opcionales(fila["tipo"])),
        "modulos_activos": mod.activos(fila["tipo"], elegidos),
    }


@router.get("/prestadores/mios")
def mis_prestadores(usuario: dict = Depends(usuario_actual)):
    sb = sb_servicio()
    miembros = (
        sb.table("prestador_miembros").select("prestador_id, rol")
        .eq("usuario_id", usuario["id"]).eq("activo", True).execute()
    ).data
    if not miembros:
        return []
    roles = {m["prestador_id"]: m["rol"] for m in miembros}
    filas = sb.table("prestadores_vista").select("*").in_("id", list(roles)).order("nombre").execute().data
    return [{**f, "mi_rol": roles[f["id"]]} for f in filas]


@router.post("/prestadores", status_code=201, dependencies=[Depends(limitar_altas)])
def crear_prestador(datos: DatosPrestador, usuario: dict = Depends(usuario_actual)):
    sb = sb_servicio()
    fila = {**_fila(datos), "estado": "pendiente", "creado_por": usuario["id"]}
    nuevo = sb.table("prestadores").insert(fila).execute().data[0]
    try:
        sb.table("prestador_miembros").insert(
            {"prestador_id": nuevo["id"], "usuario_id": usuario["id"], "rol": "titular"}
        ).execute()
    except Exception:
        sb.table("prestadores").delete().eq("id", nuevo["id"]).execute()
        raise HTTPException(500, "No se pudo dar de alta. Probá de nuevo")
    return {**_uno(nuevo["id"]), "mi_rol": "titular"}


@router.get("/admin/prestadores")
def admin_listar(
    estado: Literal["pendiente", "aprobado", "rechazado", "suspendido"] = "pendiente",
    _: dict = Depends(solo_admin),
):
    return (
        sb_servicio().table("prestadores_vista").select("*")
        .eq("estado", estado).order("creado_en", desc=True).execute().data
    )


@router.post("/admin/prestadores/{prestador_id}/{accion}")
def admin_cambiar_estado(
    prestador_id: UUID,
    accion: Literal["aprobar", "rechazar", "suspender"],
    _: dict = Depends(solo_admin),
):
    prestador_id = str(prestador_id)
    estado = {"aprobar": "aprobado", "rechazar": "rechazado", "suspender": "suspendido"}[accion]
    _uno(prestador_id)
    sb_servicio().table("prestadores").update({"estado": estado}).eq("id", prestador_id).execute()
    return _uno(prestador_id)


@router.get("/prestadores/{prestador_id}")
def ver_prestador(prestador_id: UUID, usuario: dict = Depends(usuario_actual)):
    prestador_id = str(prestador_id)
    rol = rol_en_prestador(usuario["id"], prestador_id)
    if not rol and usuario.get("rol") != "admin":
        raise HTTPException(403, "No sos parte de este prestador")
    return {**_uno(prestador_id), "mi_rol": rol}


@router.put("/prestadores/{prestador_id}")
def editar_prestador(prestador_id: UUID, datos: DatosPrestador, usuario: dict = Depends(usuario_actual)):
    prestador_id = str(prestador_id)
    if rol_en_prestador(usuario["id"], prestador_id) != "titular" and usuario.get("rol") != "admin":
        raise HTTPException(403, "Solo el titular puede editar los datos")
    _uno(prestador_id)
    sb_servicio().table("prestadores").update(_fila(datos)).eq("id", prestador_id).execute()
    return {**_uno(prestador_id), "mi_rol": rol_en_prestador(usuario["id"], prestador_id)}


class ModulosNegocio(BaseModel):
    modulos: list[str] = Field(default_factory=list, max_length=len(mod.MODULOS))


@router.put("/prestadores/{prestador_id}/modulos")
def elegir_modulos(prestador_id: UUID, datos: ModulosNegocio, usuario: dict = Depends(usuario_actual)):
    prestador_id = str(prestador_id)
    if rol_en_prestador(usuario["id"], prestador_id) != "titular" and usuario.get("rol") != "admin":
        raise HTTPException(403, "Solo el titular puede elegir los módulos")
    actual = _uno(prestador_id)
    permitidos = set(mod.opcionales(actual["tipo"]))
    invalidos = [m for m in datos.modulos if m not in permitidos]
    if invalidos:
        raise HTTPException(422, f"Estos módulos no se pueden activar para este tipo de negocio: {', '.join(invalidos)}")
    elegidos = [m for m in mod.MODULOS if m in set(datos.modulos)]
    sb_servicio().table("prestadores").update({"modulos": elegidos}).eq("id", prestador_id).execute()
    return {**_uno(prestador_id), "mi_rol": rol_en_prestador(usuario["id"], prestador_id)}


class ConfigAgenda(BaseModel):
    horario: dict = Field(default_factory=dict)
    turnos_online: bool = False
    anticipacion_horas: int = Field(default=2, ge=0, le=168)
    dias_maximos: int = Field(default=30, ge=1, le=90)


@router.put("/prestadores/{prestador_id}/agenda-config")
def configurar_agenda(prestador_id: UUID, datos: ConfigAgenda, usuario: dict = Depends(usuario_actual)):
    pid = str(prestador_id)
    if rol_en_prestador(usuario["id"], pid) != "titular" and usuario.get("rol") != "admin":
        raise HTTPException(403, "Solo el titular puede cambiar el horario")
    try:
        horario = validar_horario(datos.horario)
    except ValueError as e:
        raise HTTPException(400, str(e))
    if datos.turnos_online and not horario:
        raise HTTPException(400, "Para dar turnos online cargá al menos un día de atención")
    sb_servicio().table("prestadores").update({
        "horario": horario,
        "turnos_online": datos.turnos_online,
        "anticipacion_horas": datos.anticipacion_horas,
        "dias_maximos": datos.dias_maximos,
    }).eq("id", pid).execute()
    return {**_uno(pid), "mi_rol": rol_en_prestador(usuario["id"], pid)}
