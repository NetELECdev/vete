create table public.lugares (
  id uuid primary key default gen_random_uuid(),
  nombre text not null check (char_length(nombre) between 2 and 80),
  categoria text not null check (categoria in ('gastronomia', 'alojamiento', 'plaza_parque', 'playa_rio', 'comercio', 'transporte', 'otro')),
  descripcion text check (char_length(descripcion) <= 1000),
  condiciones text check (char_length(condiciones) <= 300),
  especies text[] not null default '{perro}' check (especies <@ array['perro', 'gato', 'otro']::text[] and cardinality(especies) between 1 and 3),
  direccion text check (char_length(direccion) <= 150),
  localidad text not null check (char_length(localidad) between 2 and 80),
  provincia text check (char_length(provincia) <= 80),
  lat double precision check (lat between -90 and 90),
  lng double precision check (lng between -180 and 180),
  web text check (web ~ '^https://[^\s]{3,200}$'),
  instagram text check (instagram ~ '^[A-Za-z0-9._]{1,30}$'),
  telefono text check (telefono ~ '^\+?[0-9 ()-]{6,20}$'),
  estado text not null default 'pendiente' check (estado in ('pendiente', 'aprobado', 'rechazado', 'oculto')),
  motivo text check (char_length(motivo) <= 300),
  propuesto_por uuid references public.usuarios (id) on delete set null,
  es_prueba boolean not null default false,
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now(),
  check ((lat is null) = (lng is null))
);

create index lugares_estado_idx on public.lugares (estado, categoria);
create index lugares_propuesto_idx on public.lugares (propuesto_por, creado_en desc);

create table public.lugar_opiniones (
  id uuid primary key default gen_random_uuid(),
  lugar_id uuid not null references public.lugares (id) on delete cascade,
  usuario_id uuid not null references public.usuarios (id) on delete cascade,
  sigue boolean not null,
  comentario text check (char_length(comentario) <= 300),
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now(),
  unique (lugar_id, usuario_id)
);

alter table public.lugares enable row level security;
alter table public.lugar_opiniones enable row level security;

create trigger lugares_actualizado_en before update on public.lugares for each row execute function public.poner_actualizado_en();
create trigger lugar_opiniones_actualizado_en before update on public.lugar_opiniones for each row execute function public.poner_actualizado_en();

select tablename, rowsecurity from pg_tables where schemaname = 'public' and tablename in ('lugares', 'lugar_opiniones') order by tablename;
