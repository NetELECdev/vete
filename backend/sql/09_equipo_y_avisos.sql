create table public.prestador_invitaciones (
  id uuid primary key default gen_random_uuid(),
  prestador_id uuid not null references public.prestadores (id) on delete cascade,
  email text not null,
  rol text not null check (rol in ('titular', 'profesional', 'recepcion')),
  matricula text,
  token_hash text not null unique,
  estado text not null default 'pendiente' check (estado in ('pendiente', 'aceptada', 'cancelada')),
  invitado_por uuid references public.usuarios (id) on delete set null,
  aceptada_por uuid references public.usuarios (id) on delete set null,
  vence_en timestamptz not null default now() + interval '7 days',
  creado_en timestamptz not null default now()
);

create index prestador_invitaciones_prestador_idx on public.prestador_invitaciones (prestador_id, estado);

alter table public.prestador_invitaciones enable row level security;

alter table public.usuarios add column whatsapp_acepta boolean not null default false;
alter table public.usuarios add column whatsapp_acepta_en timestamptz;

alter table public.notificaciones drop constraint notificaciones_canal_check;
alter table public.notificaciones add constraint notificaciones_canal_check check (canal in ('email', 'whatsapp', 'push'));

select count(*) as tablas, count(*) filter (where not rowsecurity) as sin_rls from pg_tables where schemaname = 'public';
