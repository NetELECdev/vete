create table public.contenidos (
  id uuid primary key default gen_random_uuid(),
  prestador_id uuid references public.prestadores (id) on delete cascade,
  tipo text not null check (tipo in ('noticia', 'consejo', 'programa')),
  tema text not null default 'cuidados' check (tema in ('salud', 'alimentacion', 'comportamiento', 'adiestramiento', 'cuidados', 'adopcion', 'otro')),
  especies text[] not null default '{}',
  titulo text not null check (char_length(titulo) between 3 and 120),
  resumen text check (resumen is null or char_length(resumen) <= 300),
  cuerpo text check (cuerpo is null or char_length(cuerpo) <= 20000),
  foto text check (foto is null or char_length(foto) <= 200),
  estado text not null default 'borrador' check (estado in ('borrador', 'publicado', 'oculto')),
  oculto_motivo text check (oculto_motivo is null or char_length(oculto_motivo) <= 300),
  es_prueba boolean not null default false,
  publicado_en timestamptz,
  autor_id uuid references public.usuarios (id) on delete set null,
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now()
);

create index contenidos_publicados_idx on public.contenidos (estado, publicado_en desc);
create index contenidos_prestador_idx on public.contenidos (prestador_id);

create table public.programa_lecciones (
  id uuid primary key default gen_random_uuid(),
  contenido_id uuid not null references public.contenidos (id) on delete cascade,
  orden integer not null check (orden between 1 and 60),
  titulo text not null check (char_length(titulo) between 2 and 120),
  cuerpo text check (cuerpo is null or char_length(cuerpo) <= 5000),
  minutos integer check (minutos is null or minutos between 1 and 240),
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now()
);

create index programa_lecciones_contenido_idx on public.programa_lecciones (contenido_id, orden);

create table public.programa_progreso (
  id uuid primary key default gen_random_uuid(),
  usuario_id uuid not null references public.usuarios (id) on delete cascade,
  leccion_id uuid not null references public.programa_lecciones (id) on delete cascade,
  contenido_id uuid not null references public.contenidos (id) on delete cascade,
  hecha_en timestamptz not null default now(),
  unique (usuario_id, leccion_id)
);

create index programa_progreso_usuario_idx on public.programa_progreso (usuario_id, contenido_id);

alter table public.contenidos enable row level security;
alter table public.programa_lecciones enable row level security;
alter table public.programa_progreso enable row level security;

create trigger contenidos_actualizado_en before update on public.contenidos for each row execute function public.poner_actualizado_en();
create trigger programa_lecciones_actualizado_en before update on public.programa_lecciones for each row execute function public.poner_actualizado_en();

select tablename, rowsecurity from pg_tables where schemaname = 'public' and tablename in ('contenidos', 'programa_lecciones', 'programa_progreso');
