from functools import lru_cache

from supabase import Client, create_client

from config import config


@lru_cache
def sb_servicio() -> Client:
    c = config()
    return create_client(c.supabase_url, c.supabase_service_role_key)


def nuevo_cliente_auth() -> Client:
    c = config()
    return create_client(c.supabase_url, c.supabase_anon_key)
