alter table public.gastos add column atencion_id uuid references public.atenciones (id) on delete set null;
create index gastos_atencion_idx on public.gastos (atencion_id) where atencion_id is not null;

create table public.atencion_notas (
  id uuid primary key default gen_random_uuid(),
  atencion_id uuid not null unique references public.atenciones (id) on delete cascade,
  mascota_id uuid not null references public.mascotas (id) on delete cascade,
  nota text not null check (char_length(nota) between 1 and 2000),
  editado_por uuid references public.usuarios (id) on delete set null,
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now()
);

create table public.pedidos_receta (
  id uuid primary key default gen_random_uuid(),
  receta_id uuid not null references public.recetas (id) on delete cascade,
  mascota_id uuid not null references public.mascotas (id) on delete cascade,
  prestador_id uuid not null references public.prestadores (id) on delete cascade,
  usuario_id uuid not null references public.usuarios (id) on delete cascade,
  estado text not null default 'pendiente' check (estado in ('pendiente', 'aprobado', 'rechazado', 'cancelado')),
  mensaje text check (mensaje is null or char_length(mensaje) <= 500),
  respuesta text check (respuesta is null or char_length(respuesta) <= 500),
  respondido_por uuid references public.usuarios (id) on delete set null,
  respondido_en timestamptz,
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now()
);

create unique index pedidos_receta_pendiente_unico on public.pedidos_receta (receta_id) where estado = 'pendiente';
create index pedidos_receta_prestador_idx on public.pedidos_receta (prestador_id, estado, creado_en desc);
create index pedidos_receta_mascota_idx on public.pedidos_receta (mascota_id, creado_en desc);

alter table public.atencion_notas enable row level security;
alter table public.pedidos_receta enable row level security;

create trigger atencion_notas_actualizado_en before update on public.atencion_notas for each row execute function public.poner_actualizado_en();
create trigger pedidos_receta_actualizado_en before update on public.pedidos_receta for each row execute function public.poner_actualizado_en();

select tablename, rowsecurity from pg_tables where schemaname = 'public' and tablename in ('atencion_notas', 'pedidos_receta');
