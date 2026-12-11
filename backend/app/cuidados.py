import logging
from datetime import date, datetime, time, timedelta

from avisos import ZONA
from config import config
from supabase_cliente import sb_servicio

log = logging.getLogger("vete.cuidados")

VENTANA_ATRAS = timedelta(minutes=5)
VENTANA_ADELANTE = timedelta(minutes=10)


def _fecha(v) -> date | None:
    if v is None or isinstance(v, date):
        return v
    return date.fromisoformat(str(v)[:10])


def tomas_del_dia(c: dict, dia: date) -> list[datetime]:
    desde, hasta = _fecha(c["desde"]), _fecha(c.get("hasta"))
    if not c.get("activo", True) or dia < desde or (hasta and dia > hasta):
        return []
    if (dia - desde).days % (c.get("cada_dias") or 1):
        return []
    tomas = []
    for h in sorted(set(c.get("horarios") or [])):
        hh, mm = (int(x) for x in h.split(":"))
        tomas.append(datetime.combine(dia, time(hh, mm), ZONA))
    return tomas


def clave_toma(cuidado_id: str, toma: datetime) -> str:
    return f"cuidado:{cuidado_id}:{toma.astimezone(ZONA).isoformat()}"


def generar_avisos(ahora: datetime | None = None) -> int:
    ahora = (ahora or datetime.now(ZONA)).astimezone(ZONA)
    inicio, fin = ahora - VENTANA_ATRAS, ahora + VENTANA_ADELANTE
    sb = sb_servicio()
    cuidados = (
        sb.table("cuidados")
        .select("id, mascota_id, tipo, nombre, detalle, horarios, cada_dias, desde, hasta, activo, creado_por, "
                "mascota:mascotas(nombre), usuario:usuarios!cuidados_creado_por_fkey(nombre, email)")
        .eq("activo", True).eq("avisar", True).lte("desde", fin.date().isoformat()).execute().data
    )
    pendientes = []
    for c in cuidados:
        u = c.get("usuario") or {}
        if not u.get("email"):
            continue
        for dia in sorted({inicio.date(), fin.date()}):
            for t in tomas_del_dia(c, dia):
                if inicio < t <= fin:
                    pendientes.append((c, u, t))
    if not pendientes:
        return 0
    claves = [clave_toma(c["id"], t) for c, _, t in pendientes]
    ya = {
        n["datos"]["clave"] for n in
        sb.table("notificaciones").select("datos").in_("datos->>clave", claves).execute().data
    }
    hechos = {
        (r["cuidado_id"], datetime.fromisoformat(r["programado_para"]).astimezone(ZONA))
        for r in sb.table("cuidado_registros").select("cuidado_id, programado_para")
        .in_("cuidado_id", list({c["id"] for c, _, _ in pendientes}))
        .gte("programado_para", inicio.isoformat()).lte("programado_para", fin.isoformat()).execute().data
    }
    filas = []
    for c, u, t in pendientes:
        clave = clave_toma(c["id"], t)
        if clave in ya or (c["id"], t) in hechos:
            continue
        mascota = (c.get("mascota") or {}).get("nombre", "tu mascota")
        detalle = f" ({c['detalle']})" if c.get("detalle") else ""
        filas.append({
            "usuario_id": c["creado_por"],
            "email": u["email"],
            "canal": "email",
            "tipo": "cuidado_hora",
            "asunto": f"{t:%H:%M}: {c['nombre']} para {mascota}",
            "cuerpo": f"Es la hora de {c['nombre']}{detalle} para {mascota}. Cuando esté hecho, marcalo en Vete.",
            "datos": {
                "clave": clave,
                "cuidado_id": c["id"],
                "nombre": u.get("nombre"),
                "mascota": mascota,
                "link": f"{config().frontend_url}/mascota/{c['mascota_id']}?ver=cuidados",
            },
            "programada_para": t.isoformat(),
        })
    if filas:
        sb.table("notificaciones").insert(filas).execute()
    return len(filas)
