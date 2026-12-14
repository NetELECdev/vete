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
    api_publica: str = "http://localhost:8000/api/v1"
    entorno: str = "desarrollo"
    resend_api_key: str = ""
    avisos_email_remitente: str = "Vete <onboarding@resend.dev>"
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_whatsapp_desde: str = "whatsapp:+17372508034"
    twilio_plantillas: str = ""
    avisos_whatsapp: bool = True
    whatsapp_ar_sin_9: bool = False
    avisos_redirigir_email: str = ""
    avisos_redirigir_whatsapp: str = ""
    avisos_automaticos: bool = False
    tareas_token: str = ""
    anthropic_api_key: str = ""
    asistente_activo: bool = True
    asistente_modelo: str = "claude-opus-5-5"
    asistente_mensajes_dia: int = 20

    @property
    def whatsapp_activo(self) -> bool:
        return self.avisos_whatsapp and bool(self.twilio_account_sid and self.twilio_auth_token)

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
