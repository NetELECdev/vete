create table public.cuidados (
  id uuid primary key default gen_random_uuid(),
  mascota_id uuid not null references public.mascotas (id) on delete cascade,
  tipo text not null check (tipo in ('medicacion', 'comida', 'higiene', 'otro')),
  nombre text not null check (char_length(nombre) between 2 and 120),
  detalle text,
  horarios text[] not null default '{}',
  cada_dias integer not null default 1 check (cada_dias between 1 and 365),
  desde date not null default current_date,
  hasta date,
  avisar boolean not null default true,
  activo boolean not null default true,
  receta_id uuid references public.recetas (id) on delete set null,
  creado_por uuid references public.usuarios (id) on delete set null,
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now(),
  check (hasta is null or hasta >= desde),
  check (cardinality(horarios) <= 8)
);

create table public.cuidado_registros (
  id uuid primary key default gen_random_uuid(),
  cuidado_id uuid not null references public.cuidados (id) on delete cascade,
  mascota_id uuid not null references public.mascotas (id) on delete cascade,
  programado_para timestamptz not null,
  hecho_en timestamptz not null default now(),
  omitido boolean not null default false,
  nota text,
  hecho_por uuid references public.usuarios (id) on delete set null,
  creado_en timestamptz not null default now(),
  unique (cuidado_id, programado_para)
);

create index cuidados_mascota_idx on public.cuidados (mascota_id) where activo;
create index cuidados_activos_idx on public.cuidados (activo, avisar);
create index cuidado_registros_mascota_idx on public.cuidado_registros (mascota_id, programado_para desc);
create index notificaciones_clave_idx on public.notificaciones ((datos ->> 'clave'));

alter table public.cuidados enable row level security;
alter table public.cuidado_registros enable row level security;

create trigger cuidados_actualizado_en before update on public.cuidados for each row execute function public.poner_actualizado_en();

select tablename, rowsecurity from pg_tables where schemaname = 'public' and tablename in ('cuidados', 'cuidado_registros');
