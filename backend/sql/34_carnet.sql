create table public.carnet_links (
  id uuid primary key default gen_random_uuid(),
  mascota_id uuid not null references public.mascotas (id) on delete cascade,
  token_hash text not null unique,
  etiqueta text check (char_length(etiqueta) <= 60),
  incluir_contacto boolean not null default false,
  creado_por uuid references public.usuarios (id) on delete set null,
  vence_en timestamptz not null,
  revocado_en timestamptz,
  vistas integer not null default 0,
  ultima_vista_en timestamptz,
  creado_en timestamptz not null default now()
);

create index carnet_links_mascota_idx on public.carnet_links (mascota_id, creado_en desc);

alter table public.carnet_links enable row level security;

create or replace function public.ver_carnet_link(p_token_hash text)
returns uuid
language sql
security definer
set search_path = public
as $$
  update public.carnet_links
     set vistas = vistas + 1, ultima_vista_en = now()
   where token_hash = p_token_hash and revocado_en is null and vence_en > now()
  returning id;
$$;

revoke execute on function public.ver_carnet_link(text) from public, anon, authenticated;
grant execute on function public.ver_carnet_link(text) to service_role;

select tablename, rowsecurity from pg_tables where schemaname = 'public' and tablename = 'carnet_links';
