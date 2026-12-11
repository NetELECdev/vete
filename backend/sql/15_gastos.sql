create table public.gastos (
  id uuid primary key default gen_random_uuid(),
  mascota_id uuid not null references public.mascotas (id) on delete cascade,
  categoria text not null check (categoria in ('veterinaria', 'alimento', 'medicamentos', 'higiene', 'accesorios', 'guarderia', 'paseos', 'seguro', 'otros')),
  descripcion text check (descripcion is null or char_length(descripcion) <= 200),
  monto numeric(12, 2) not null check (monto > 0),
  moneda text not null default 'ARS' check (moneda in ('ARS', 'USD')),
  fecha date not null default current_date,
  cargado_por uuid references public.usuarios (id) on delete set null,
  creado_en timestamptz not null default now()
);

create index gastos_mascota_fecha_idx on public.gastos (mascota_id, fecha desc);

alter table public.gastos enable row level security;

select tablename, rowsecurity from pg_tables where schemaname = 'public' and tablename = 'gastos';
