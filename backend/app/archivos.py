import logging

from supabase_cliente import sb_servicio

BUCKET = "vete-archivos"
MAX_BYTES = 10 * 1024 * 1024
TIPOS_MIME = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp", "application/pdf": "pdf"}
VIGENCIA_LINK = 3600

log = logging.getLogger("vete.archivos")


def _bucket():
    return sb_servicio().storage.from_(BUCKET)


def links_firmados(rutas: list[str | None]) -> dict[str, str]:
    rutas = sorted({r for r in rutas if r and not r.startswith("http")})
    if not rutas:
        return {}
    try:
        res = _bucket().create_signed_urls(rutas, VIGENCIA_LINK)
    except Exception:
        log.exception("No se pudieron firmar los links de %d archivos", len(rutas))
        return {}
    return {r["path"]: r["signedURL"] for r in res if r.get("signedURL") and not r.get("error")}


def con_foto(mascotas: list[dict]) -> list[dict]:
    links = links_firmados([m.get("foto_url") for m in mascotas])
    for m in mascotas:
        m["foto"] = links.get(m.get("foto_url") or "")
        m.pop("foto_url", None)
    return mascotas


def con_links(adjuntos: list[dict]) -> list[dict]:
    links = links_firmados([a.get("ruta_storage") for a in adjuntos])
    for a in adjuntos:
        a["url"] = links.get(a.pop("ruta_storage", "") or "")
    return adjuntos


def link_de_subida(ruta: str) -> str:
    return _bucket().create_signed_upload_url(ruta)["signed_url"]


def info(ruta: str) -> dict | None:
    try:
        return _bucket().info(ruta)
    except Exception:
        return None


def borrar(rutas: list[str]) -> None:
    rutas = [r for r in rutas if r]
    if not rutas:
        return
    try:
        _bucket().remove(rutas)
    except Exception:
        log.exception("No se pudieron borrar %s", rutas)


def copiar(desde: str, hasta: str) -> bool:
    try:
        _bucket().copy(desde, hasta)
        return True
    except Exception:
        log.exception("No se pudo copiar %s a %s", desde, hasta)
        return False
