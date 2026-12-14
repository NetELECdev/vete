create table public.campanas (
  id uuid primary key default gen_random_uuid(),
  prestador_id uuid not null references public.prestadores (id) on delete cascade,
  titulo text not null check (char_length(titulo) between 3 and 90),
  tipo text not null check (tipo in ('dinero', 'insumos', 'voluntariado', 'castracion', 'vacunacion', 'otro')),
  descripcion text check (descripcion is null or char_length(descripcion) <= 3000),
  necesita text check (necesita is null or char_length(necesita) <= 1000),
  meta_monto numeric(12, 2) check (meta_monto is null or meta_monto > 0),
  recaudado_extra numeric(12, 2) not null default 0 check (recaudado_extra >= 0),
  alias_pago text check (alias_pago is null or alias_pago ~ '^([A-Za-z0-9.\-]{6,20}|[0-9]{22})$'),
  titular_cuenta text check (titular_cuenta is null or char_length(titular_cuenta) <= 80),
  link_pago text check (link_pago is null or (link_pago ~ '^https://' and char_length(link_pago) <= 300)),
  lugar text check (lugar is null or char_length(lugar) <= 200),
  desde date not null default current_date,
  hasta date,
  foto text check (foto is null or char_length(foto) <= 200),
  estado text not null default 'activa' check (estado in ('activa', 'pausada', 'terminada')),
  creado_por uuid references public.usuarios (id) on delete set null,
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now(),
  check (hasta is null or hasta >= desde)
);

create index campanas_estado_idx on public.campanas (estado, desde desc);
create index campanas_prestador_idx on public.campanas (prestador_id, estado);

create table public.campana_aportes (
  id uuid primary key default gen_random_uuid(),
  campana_id uuid not null references public.campanas (id) on delete cascade,
  usuario_id uuid not null references public.usuarios (id) on delete cascade,
  tipo text not null check (tipo in ('dinero', 'insumos', 'voluntariado')),
  monto numeric(12, 2) check (monto is null or (monto > 0 and monto <= 100000000)),
  detalle text check (detalle is null or char_length(detalle) <= 500),
  estado text not null default 'avisado' check (estado in ('avisado', 'recibido', 'no_recibido')),
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now(),
  check (tipo <> 'dinero' or monto is not null)
);

create index campana_aportes_campana_idx on public.campana_aportes (campana_id, estado);
create index campana_aportes_usuario_idx on public.campana_aportes (usuario_id, creado_en desc);

alter table public.campanas enable row level security;
alter table public.campana_aportes enable row level security;

create trigger campanas_actualizado_en before update on public.campanas for each row execute function public.poner_actualizado_en();
create trigger campana_aportes_actualizado_en before update on public.campana_aportes for each row execute function public.poner_actualizado_en();

select tablename, rowsecurity from pg_tables where schemaname = 'public' and tablename in ('campanas', 'campana_aportes');
