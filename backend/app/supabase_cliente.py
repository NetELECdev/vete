from functools import lru_cache

from supabase import Client, ClientOptions, create_client

from config import config


@lru_cache
def sb_servicio() -> Client:
    c = config()
    return create_client(
        c.supabase_url,
        c.supabase_service_role_key,
        options=ClientOptions(auto_refresh_token=False, persist_session=False),
    )


def nuevo_cliente_auth() -> Client:
    c = config()
    return create_client(
        c.supabase_url,
        c.supabase_anon_key,
        options=ClientOptions(auto_refresh_token=False, persist_session=False, flow_type="implicit"),
    )
