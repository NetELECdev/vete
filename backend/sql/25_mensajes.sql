create table public.mensajes (
  id uuid primary key default gen_random_uuid(),
  prestador_id uuid not null references public.prestadores (id) on delete cascade,
  estadia_id uuid references public.estadias (id) on delete cascade,
  turno_id uuid references public.turnos (id) on delete cascade,
  autor_id uuid references public.usuarios (id) on delete set null,
  lado text not null check (lado in ('tutor', 'negocio')),
  texto text check (texto is null or char_length(texto) between 1 and 2000),
  foto_ruta text check (foto_ruta is null or char_length(foto_ruta) <= 200),
  leido_en timestamptz,
  creado_en timestamptz not null default now(),
  check (num_nonnulls(estadia_id, turno_id) = 1),
  check (texto is not null or foto_ruta is not null)
);

create index mensajes_estadia_idx on public.mensajes (estadia_id, creado_en) where estadia_id is not null;
create index mensajes_turno_idx on public.mensajes (turno_id, creado_en) where turno_id is not null;
create index mensajes_sin_leer_idx on public.mensajes (prestador_id, lado) where leido_en is null;

alter table public.mensajes enable row level security;

select tablename, rowsecurity from pg_tables where schemaname = 'public' and tablename = 'mensajes';
