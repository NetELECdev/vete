alter table public.prestadores add column if not exists es_prueba boolean not null default false;

create or replace view public.prestadores_vista
with (security_invoker = true)
as
select
  p.id,
  p.tipo,
  p.nombre,
  p.descripcion,
  p.telefono,
  p.email,
  p.direccion,
  p.localidad,
  p.provincia,
  extensions.st_y(p.ubicacion::extensions.geometry) as lat,
  extensions.st_x(p.ubicacion::extensions.geometry) as lng,
  p.horario,
  p.logo_url,
  p.estado,
  p.creado_por,
  p.creado_en,
  p.actualizado_en,
  p.turnos_online,
  p.anticipacion_horas,
  p.dias_maximos,
  p.es_prueba
from public.prestadores p;

create table public.productos (
  id uuid primary key default gen_random_uuid(),
  prestador_id uuid not null references public.prestadores (id) on delete cascade,
  nombre text not null check (char_length(nombre) between 2 and 120),
  marca text check (marca is null or char_length(marca) <= 60),
  categoria text not null check (categoria in ('alimento', 'snacks', 'higiene', 'farmacia', 'accesorios', 'juguetes', 'camas', 'otros')),
  especie text check (especie is null or especie in ('perro', 'gato', 'ave', 'conejo', 'roedor', 'reptil', 'otro')),
  etapa text check (etapa is null or etapa in ('cachorro', 'adulto', 'senior', 'todas')),
  presentacion_kg numeric(8, 3) check (presentacion_kg is null or presentacion_kg > 0),
  proteina_pct numeric(5, 2) check (proteina_pct is null or proteina_pct between 0 and 100),
  grasa_pct numeric(5, 2) check (grasa_pct is null or grasa_pct between 0 and 100),
  descripcion text check (descripcion is null or char_length(descripcion) <= 500),
  precio numeric(12, 2) not null check (precio >= 0),
  precio_oferta numeric(12, 2) check (precio_oferta is null or precio_oferta >= 0),
  oferta_hasta date,
  stock integer check (stock is null or stock >= 0),
  sku text check (sku is null or char_length(sku) <= 40),
  activo boolean not null default true,
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now(),
  unique (prestador_id, sku)
);

create index productos_prestador_idx on public.productos (prestador_id, activo, nombre);
create index productos_alimento_idx on public.productos (especie, etapa) where categoria = 'alimento' and activo;

alter table public.productos enable row level security;

create trigger productos_actualizado_en before update on public.productos for each row execute function public.poner_actualizado_en();

select tablename, rowsecurity from pg_tables where schemaname = 'public' and tablename = 'productos';
