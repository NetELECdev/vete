create table public.resenas (
  id uuid primary key default gen_random_uuid(),
  prestador_id uuid not null references public.prestadores (id) on delete cascade,
  turno_id uuid not null unique references public.turnos (id) on delete cascade,
  usuario_id uuid not null references public.usuarios (id) on delete cascade,
  puntaje smallint not null check (puntaje between 1 and 5),
  comentario text check (comentario is null or char_length(comentario) <= 1000),
  respuesta text check (respuesta is null or char_length(respuesta) <= 1000),
  respondida_en timestamptz,
  reportada boolean not null default false,
  reporte_motivo text,
  oculta boolean not null default false,
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now()
);

create index resenas_prestador_idx on public.resenas (prestador_id, creado_en desc) where not oculta;
create index resenas_reportadas_idx on public.resenas (reportada) where reportada and not oculta;

alter table public.resenas enable row level security;

create trigger resenas_actualizado_en before update on public.resenas for each row execute function public.poner_actualizado_en();

select tablename, rowsecurity from pg_tables where schemaname = 'public' and tablename = 'resenas';
