create table public.perdidas (
  id uuid primary key default gen_random_uuid(),
  usuario_id uuid not null references public.usuarios (id) on delete cascade,
  mascota_id uuid references public.mascotas (id) on delete set null,
  tipo text not null check (tipo in ('perdida', 'encontrada')),
  especie text not null check (especie in ('perro', 'gato', 'ave', 'conejo', 'roedor', 'reptil', 'otro')),
  nombre text check (char_length(nombre) <= 60),
  sexo text not null default 'desconocido' check (sexo in ('macho', 'hembra', 'desconocido')),
  tamano text check (tamano in ('chico', 'mediano', 'grande')),
  color text check (char_length(color) <= 80),
  descripcion text not null check (char_length(descripcion) between 10 and 2000),
  fotos text[] not null default '{}' check (cardinality(fotos) <= 4),
  zona text not null check (char_length(zona) between 3 and 120),
  lat double precision check (lat between -90 and 90),
  lng double precision check (lng between -180 and 180),
  ocurrido_el date not null,
  telefono text check (telefono ~ '^\+?[0-9 ()-]{6,20}$'),
  estado text not null default 'activa' check (estado in ('activa', 'resuelta', 'oculta')),
  resuelta_en timestamptz,
  oculta_motivo text check (char_length(oculta_motivo) <= 300),
  reportes integer not null default 0,
  es_prueba boolean not null default false,
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now(),
  check ((lat is null) = (lng is null))
);

create index perdidas_listado_idx on public.perdidas (estado, tipo, creado_en desc);
create index perdidas_usuario_idx on public.perdidas (usuario_id, creado_en desc);
create unique index perdidas_una_activa_por_mascota on public.perdidas (mascota_id) where mascota_id is not null and estado = 'activa';

create table public.perdida_contactos (
  id uuid primary key default gen_random_uuid(),
  perdida_id uuid not null references public.perdidas (id) on delete cascade,
  usuario_id uuid not null references public.usuarios (id) on delete cascade,
  mensaje text not null check (char_length(mensaje) between 5 and 1000),
  telefono text check (telefono ~ '^\+?[0-9 ()-]{6,20}$'),
  creado_en timestamptz not null default now()
);

create index perdida_contactos_perdida_idx on public.perdida_contactos (perdida_id, creado_en desc);

create table public.placas (
  codigo text primary key check (codigo ~ '^[A-HJ-NP-Z2-9]{8}$'),
  mascota_id uuid not null unique references public.mascotas (id) on delete cascade,
  activa boolean not null default true,
  mensaje text check (char_length(mensaje) <= 300),
  mostrar_telefono boolean not null default false,
  telefono text check (telefono ~ '^\+?[0-9 ()-]{6,20}$'),
  mostrar_salud boolean not null default true,
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now(),
  check (not mostrar_telefono or telefono is not null)
);

create table public.placa_hallazgos (
  id uuid primary key default gen_random_uuid(),
  mascota_id uuid not null references public.mascotas (id) on delete cascade,
  nombre text check (char_length(nombre) <= 80),
  telefono text check (telefono ~ '^\+?[0-9 ()-]{6,20}$'),
  mensaje text not null check (char_length(mensaje) between 5 and 1000),
  lat double precision check (lat between -90 and 90),
  lng double precision check (lng between -180 and 180),
  creado_en timestamptz not null default now()
);

create index placa_hallazgos_mascota_idx on public.placa_hallazgos (mascota_id, creado_en desc);

alter table public.perdidas enable row level security;
alter table public.perdida_contactos enable row level security;
alter table public.placas enable row level security;
alter table public.placa_hallazgos enable row level security;

create trigger perdidas_actualizado_en before update on public.perdidas for each row execute function public.poner_actualizado_en();
create trigger placas_actualizado_en before update on public.placas for each row execute function public.poner_actualizado_en();

select tablename, rowsecurity from pg_tables where schemaname = 'public' and tablename in ('perdidas', 'perdida_contactos', 'placas', 'placa_hallazgos') order by tablename;
