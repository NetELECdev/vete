"""Borrado de la cuenta por el propio usuario.

Criterios:
- Mascota con otros tutores activos: queda con ellos. Si el que se va era titular, pasa a titular
  el familiar (o cuidador) más antiguo.
- Mascota sin otros tutores y con historia en alguna veterinaria (es paciente): la mascota queda en
  los registros de esa veterinaria (la historia clínica es del profesional), pero se borra todo lo
  de la familia: cuidados, gastos, chapita, carnets compartidos, memorial y la foto.
- Mascota sin otros tutores y sin historia en ninguna veterinaria: se borra entera.
- Negocio donde es el único titular y hay más gente en el equipo: no se puede borrar hasta nombrar
  otro titular en Equipo. Si es la única persona del negocio, el negocio queda suspendido (deja de
  aparecer en Explorar) y sus registros se conservan.
- Reservas, turnos o pedidos en curso: hay que cancelarlos o esperar a que terminen.
- Último admin de Vete: no se puede borrar.
- Lo demás (reseñas, mensajes, solicitudes, avisos, aportes, puntos, datos) se borra o queda sin
  autor según las reglas de cada tabla.
"""

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from archivos import borrar
from deps import Limitador, usuario_actual
from supabase_cliente import sb_servicio

router = APIRouter(prefix="/mi-cuenta", tags=["cuenta"])

ZONA = ZoneInfo("America/Argentina/Buenos_Aires")
limitar_borrado = Limitador(5, 3600, "Probaste muchas veces seguidas. Esperá un rato")
ORDEN_SUCESION = {"familiar": 0, "cuidador": 1}


def _plan(usuario: dict) -> dict:
    sb = sb_servicio()
    uid = usuario["id"]
    bloqueos: list[str] = []

    mias = (
        sb.table("mascota_tutores").select("mascota_id, rol, mascota:mascotas(nombre, foto_url)")
        .eq("usuario_id", uid).eq("estado", "activo").execute().data
    )
    ids = [m["mascota_id"] for m in mias]
    otros: dict[str, list[dict]] = {}
    pacientes: dict[str, list[str]] = {}
    if ids:
        for t in (
            sb.table("mascota_tutores").select("id, mascota_id, rol, creado_en")
            .in_("mascota_id", ids).eq("estado", "activo").neq("usuario_id", uid).not_.is_("usuario_id", "null").execute().data
        ):
            otros.setdefault(t["mascota_id"], []).append(t)
        for p in sb.table("pacientes").select("mascota_id, prestador:prestadores(nombre)").in_("mascota_id", ids).execute().data:
            pacientes.setdefault(p["mascota_id"], []).append((p.get("prestador") or {}).get("nombre") or "una veterinaria")

    quedan_con_otros, quedan_en_vete, se_borran, ascensos = [], [], [], []
    for m in mias:
        mid, nombre = m["mascota_id"], (m.get("mascota") or {}).get("nombre") or "Mascota"
        if otros.get(mid):
            quedan_con_otros.append({"id": mid, "nombre": nombre})
            if m["rol"] == "titular":
                sucesor = sorted(otros[mid], key=lambda t: (ORDEN_SUCESION.get(t["rol"], 2), t["creado_en"]))[0]
                ascensos.append(sucesor["id"])
        elif pacientes.get(mid):
            quedan_en_vete.append({"id": mid, "nombre": nombre, "donde": sorted(set(pacientes[mid])), "foto": (m.get("mascota") or {}).get("foto_url")})
        else:
            se_borran.append({"id": mid, "nombre": nombre, "foto": (m.get("mascota") or {}).get("foto_url")})

    solas = [m["id"] for m in quedan_en_vete + se_borran]
    ahora = datetime.now(timezone.utc).isoformat()
    if solas:
        turnos = (
            sb.table("turnos").select("id, inicio, mascota:mascotas(nombre), prestador:prestadores(nombre)")
            .in_("mascota_id", solas).in_("estado", ["pedido", "confirmado"]).gte("inicio", ahora).limit(20).execute().data
        )
        for t in turnos:
            cuando = datetime.fromisoformat(t["inicio"]).astimezone(ZONA).strftime("%d/%m %H:%M")
            bloqueos.append(f"Turno de {(t.get('mascota') or {}).get('nombre')} en {(t.get('prestador') or {}).get('nombre')} el {cuando}: cancelalo desde Mis mascotas.")
    hoy = datetime.now(ZONA).date().isoformat()
    for e in (
        sb.table("estadias").select("id, desde, prestador:prestadores(nombre)")
        .eq("usuario_id", uid).in_("estado", ["pedida", "confirmada"]).gte("hasta", hoy).limit(20).execute().data
    ):
        bloqueos.append(f"Estadía en {(e.get('prestador') or {}).get('nombre')} desde el {e['desde'][8:10]}/{e['desde'][5:7]}: cancelala desde Mi cuenta o esperá a que termine.")
    for p in (
        sb.table("pedidos").select("id, estado, prestador:prestadores(nombre)")
        .eq("usuario_id", uid).in_("estado", ["nuevo", "confirmado", "listo", "enviado"]).limit(20).execute().data
    ):
        bloqueos.append(f"Pedido a {(p.get('prestador') or {}).get('nombre')} en curso: cancelalo o esperá a que se entregue.")

    negocios_a_suspender = []
    for mm in (
        sb.table("prestador_miembros").select("prestador_id, rol, prestador:prestadores(nombre)")
        .eq("usuario_id", uid).eq("activo", True).execute().data
    ):
        if mm["rol"] != "titular":
            continue
        pid = mm["prestador_id"]
        equipo = sb.table("prestador_miembros").select("usuario_id, rol").eq("prestador_id", pid).eq("activo", True).neq("usuario_id", uid).execute().data
        nombre = (mm.get("prestador") or {}).get("nombre") or "tu negocio"
        if not equipo:
            negocios_a_suspender.append({"id": pid, "nombre": nombre})
        elif not any(x["rol"] == "titular" for x in equipo):
            bloqueos.append(f"Sos el único titular de {nombre}: nombrá otro titular en la pestaña Equipo del negocio.")

    if usuario.get("rol") == "admin":
        admins = sb.table("usuarios").select("id").eq("rol", "admin").neq("id", uid).limit(1).execute().data
        if not admins:
            bloqueos.append("Sos el único admin de Vete: primero hay que nombrar otro admin.")

    return {
        "bloqueos": bloqueos,
        "quedan_con_otros": quedan_con_otros,
        "quedan_en_vete": quedan_en_vete,
        "se_borran": se_borran,
        "negocios_a_suspender": negocios_a_suspender,
        "_ascensos": ascensos,
    }


def _publico(plan: dict) -> dict:
    return {
        "puede": not plan["bloqueos"],
        "bloqueos": plan["bloqueos"],
        "quedan_con_otros": [m["nombre"] for m in plan["quedan_con_otros"]],
        "quedan_en_vete": [{"nombre": m["nombre"], "donde": m["donde"]} for m in plan["quedan_en_vete"]],
        "se_borran": [m["nombre"] for m in plan["se_borran"]],
        "negocios_a_suspender": [n["nombre"] for n in plan["negocios_a_suspender"]],
    }


@router.get("/borrado")
def ver_borrado(usuario: dict = Depends(usuario_actual)):
    return _publico(_plan(usuario))


class Confirmacion(BaseModel):
    email: str = Field(min_length=3, max_length=320)


@router.post("/borrar", dependencies=[Depends(limitar_borrado)])
def borrar_cuenta(datos: Confirmacion, usuario: dict = Depends(usuario_actual)):
    if datos.email.strip().lower() != (usuario.get("email") or "").strip().lower():
        raise HTTPException(400, "El email no coincide con el de tu cuenta")
    plan = _plan(usuario)
    if plan["bloqueos"]:
        raise HTTPException(409, "Todavía no se puede borrar la cuenta: " + " ".join(plan["bloqueos"]))
    sb = sb_servicio()
    uid = usuario["id"]
    fotos_perdidas = [f for p in sb.table("perdidas").select("fotos").eq("usuario_id", uid).execute().data for f in (p.get("fotos") or [])]

    try:
        sb.auth.admin.delete_user(uid)
    except Exception:
        raise HTTPException(500, "No se pudo borrar la cuenta. Probá de nuevo en un rato")

    for tid in plan["_ascensos"]:
        sb.table("mascota_tutores").update({"rol": "titular"}).eq("id", tid).execute()
    for n in plan["negocios_a_suspender"]:
        sb.table("prestadores").update({"estado": "suspendido"}).eq("id", n["id"]).execute()
    se_borran = [m["id"] for m in plan["se_borran"]]
    if se_borran:
        sb.table("mascotas").delete().in_("id", se_borran).execute()
    en_vete = [m["id"] for m in plan["quedan_en_vete"]]
    if en_vete:
        for tabla in ("cuidado_registros", "cuidados", "gastos", "placas", "carnet_links", "memoriales"):
            sb.table(tabla).delete().in_("mascota_id", en_vete).execute()
        sb.table("mascotas").update({"foto_url": None}).in_("id", en_vete).execute()
    borrar([m["foto"] for m in plan["se_borran"] + plan["quedan_en_vete"] if m.get("foto")] + fotos_perdidas)
    return {"ok": True}
