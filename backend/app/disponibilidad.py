from datetime import date, datetime, time, timedelta

from avisos import ZONA
from supabase_cliente import sb_servicio

DIAS = ["lun", "mar", "mie", "jue", "vie", "sab", "dom"]
PASO_MIN = 15
ESTADOS_OCUPAN = ["pedido", "confirmado"]


def validar_horario(horario: dict) -> dict:
    limpio: dict[str, list[list[str]]] = {}
    for dia, franjas in (horario or {}).items():
        if dia not in DIAS:
            raise ValueError(f"Día desconocido: {dia}")
        if not isinstance(franjas, list) or len(franjas) > 3:
            raise ValueError("Hasta 3 franjas por día")
        lista = []
        for f in franjas:
            if not isinstance(f, (list, tuple)) or len(f) != 2:
                raise ValueError("Cada franja es [desde, hasta]")
            desde, hasta = time.fromisoformat(f[0]), time.fromisoformat(f[1])
            if hasta <= desde:
                raise ValueError("En cada franja, 'hasta' tiene que ser después de 'desde'")
            lista.append([desde.strftime("%H:%M"), hasta.strftime("%H:%M")])
        lista.sort()
        for a, b in zip(lista, lista[1:]):
            if b[0] < a[1]:
                raise ValueError("Las franjas de un mismo día no se pueden superponer")
        if lista:
            limpio[dia] = lista
    return limpio


def franjas_del_dia(horario: dict, fecha: date) -> list[tuple[datetime, datetime]]:
    out = []
    for desde, hasta in (horario or {}).get(DIAS[fecha.weekday()], []):
        out.append((
            datetime.combine(fecha, time.fromisoformat(desde), ZONA),
            datetime.combine(fecha, time.fromisoformat(hasta), ZONA),
        ))
    return out


def calcular_libres(
    franjas: list[tuple[datetime, datetime]],
    duracion_min: int,
    ocupados: list[tuple[datetime, datetime, str | None]],
    profesionales: list[str],
    desde_minimo: datetime,
) -> list[tuple[datetime, str | None]]:
    dur = timedelta(minutes=duracion_min)
    paso = timedelta(minutes=PASO_MIN)
    capacidad = profesionales or [None]
    libres = []
    for ini_f, fin_f in franjas:
        t = ini_f
        while t + dur <= fin_f:
            if t >= desde_minimo:
                fin = t + dur
                choques = [o for o in ocupados if o[0] < fin and o[1] > t]
                sin_asignar = sum(1 for o in choques if o[2] is None)
                ocupados_ids = {o[2] for o in choques if o[2] is not None}
                if profesionales:
                    disponibles = [p for p in profesionales if p not in ocupados_ids]
                    if len(disponibles) > sin_asignar:
                        libres.append((t, disponibles[0]))
                elif len(choques) < len(capacidad):
                    libres.append((t, None))
            t += paso
    return libres


def datos_agenda(prestador_id: str, fecha: date) -> tuple[list, list[str]]:
    sb = sb_servicio()
    ini = datetime.combine(fecha, time.min, ZONA)
    fin = ini + timedelta(days=1)
    turnos = (
        sb.table("turnos").select("inicio, fin, profesional_id")
        .eq("prestador_id", prestador_id).in_("estado", ESTADOS_OCUPAN)
        .lt("inicio", fin.isoformat()).gt("fin", ini.isoformat()).execute().data
    )
    ocupados = [(datetime.fromisoformat(t["inicio"]), datetime.fromisoformat(t["fin"]), t["profesional_id"]) for t in turnos]
    miembros = (
        sb.table("prestador_miembros").select("usuario_id, rol")
        .eq("prestador_id", prestador_id).eq("activo", True).in_("rol", ["titular", "profesional"]).execute().data
    )
    return ocupados, sorted({m["usuario_id"] for m in miembros})


def libres_para(prestador: dict, servicio: dict, fecha: date) -> list[tuple[datetime, str | None]]:
    ahora = datetime.now(ZONA)
    if fecha < ahora.date() or fecha > ahora.date() + timedelta(days=prestador.get("dias_maximos") or 30):
        return []
    franjas = franjas_del_dia(prestador.get("horario") or {}, fecha)
    if not franjas:
        return []
    ocupados, profesionales = datos_agenda(prestador["id"], fecha)
    desde_minimo = ahora + timedelta(hours=prestador.get("anticipacion_horas") or 0)
    return calcular_libres(franjas, servicio["duracion_min"], ocupados, profesionales, desde_minimo)
