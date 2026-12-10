from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

_RAIZ_BACKEND = Path(__file__).resolve().parent.parent


class Configuracion(BaseSettings):
    model_config = SettingsConfigDict(env_file=_RAIZ_BACKEND / ".env", extra="ignore")

    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    frontend_origins: str = "http://localhost:3000"
    netlify_sitio: str = ""
    frontend_url: str = "http://localhost:3000"
    entorno: str = "desarrollo"

    @property
    def origenes(self) -> list[str]:
        return [o.strip() for o in self.frontend_origins.split(",") if o.strip()]

    @property
    def origen_regex(self) -> str | None:
        if not self.netlify_sitio:
            return None
        return rf"https://([a-z0-9-]+--)?{self.netlify_sitio}\.netlify\.app"


@lru_cache
def config() -> Configuracion:
    return Configuracion()
