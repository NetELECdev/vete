"""Módulos del panel de cada negocio según su tipo.

Fijos: siempre están. Opcionales: los prende el titular en Datos (columna prestadores.modulos).
Tiene que coincidir con frontend/nuxt/utils/modulos.ts.
"""

MODULOS = (
    "agenda", "pacientes", "recetas", "estadias", "servicios", "productos", "caja",
    "adopciones", "campanas", "contenidos", "resenas", "equipo", "datos",
)

POR_TIPO: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "veterinaria": (
        ("agenda", "pacientes", "recetas", "servicios", "caja", "contenidos", "resenas", "equipo", "datos"),
        ("estadias", "productos", "adopciones", "campanas"),
    ),
    "especialista": (
        ("agenda", "pacientes", "recetas", "servicios", "contenidos", "resenas", "equipo", "datos"),
        ("caja",),
    ),
    "laboratorio": (
        ("agenda", "pacientes", "servicios", "resenas", "equipo", "datos"),
        ("caja",),
    ),
    "paseador": (
        ("agenda", "servicios", "resenas", "datos"),
        ("contenidos", "equipo"),
    ),
    "guarderia": (
        ("estadias", "servicios", "resenas", "equipo", "datos"),
        ("agenda", "productos", "caja", "contenidos"),
    ),
    "peluqueria": (
        ("agenda", "servicios", "caja", "resenas", "equipo", "datos"),
        ("productos", "contenidos"),
    ),
    "adiestrador": (
        ("agenda", "servicios", "contenidos", "resenas", "datos"),
        ("equipo",),
    ),
    "petshop": (
        ("productos", "caja", "resenas", "equipo", "datos"),
        ("contenidos",),
    ),
    "refugio": (
        ("adopciones", "campanas", "contenidos", "equipo", "datos"),
        (),
    ),
    "otro": (
        ("servicios", "resenas", "datos"),
        ("agenda", "estadias", "productos", "caja", "contenidos", "equipo", "adopciones", "campanas"),
    ),
}


def opcionales(tipo: str) -> tuple[str, ...]:
    return POR_TIPO.get(tipo, POR_TIPO["otro"])[1]


def activos(tipo: str, elegidos: list[str] | None) -> list[str]:
    """Módulos que ve el negocio: los fijos de su tipo más los opcionales que prendió, en el orden de MODULOS."""
    fijos, opc = POR_TIPO.get(tipo, POR_TIPO["otro"])
    elegidos_ok = set(elegidos or []) & set(opc)
    return [m for m in MODULOS if m in fijos or m in elegidos_ok]
