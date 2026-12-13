create table public.paseo_recorridos (
  id uuid primary key default gen_random_uuid(),
  turno_id uuid not null unique references public.turnos (id) on delete cascade,
  prestador_id uuid not null references public.prestadores (id) on delete cascade,
  iniciado_por uuid references public.usuarios (id) on delete set null,
  iniciado_en timestamptz not null default now(),
  terminado_en timestamptz,
  distancia_m numeric(10, 1) not null default 0,
  puntos integer not null default 0,
  ultimo_lat double precision,
  ultimo_lng double precision,
  ultimo_en timestamptz
);

create table public.paseo_puntos (
  id bigint generated always as identity primary key,
  recorrido_id uuid not null references public.paseo_recorridos (id) on delete cascade,
  lat double precision not null check (lat between -90 and 90),
  lng double precision not null check (lng between -180 and 180),
  precision_m real,
  registrado_en timestamptz not null
);

create index paseo_puntos_recorrido_idx on public.paseo_puntos (recorrido_id, registrado_en);
create index paseo_recorridos_prestador_idx on public.paseo_recorridos (prestador_id, iniciado_en desc);

alter table public.paseo_recorridos enable row level security;
alter table public.paseo_puntos enable row level security;

select tablename, rowsecurity from pg_tables where schemaname = 'public' and tablename in ('paseo_recorridos', 'paseo_puntos');
