alter table public.estadias add column if not exists respondida_en timestamptz;
alter table public.pedidos add column if not exists respondido_en timestamptz;
alter table public.adopcion_solicitudes add column if not exists respondida_en timestamptz;

create or replace function public.marcar_respuesta()
returns trigger
language plpgsql
as $$
begin
  if tg_table_name = 'estadias' then
    if old.estado = 'pedida' and new.estado in ('confirmada', 'rechazada') and new.respondida_en is null then
      new.respondida_en := now();
    end if;
  elsif tg_table_name = 'pedidos' then
    if old.estado = 'nuevo' and new.estado = 'confirmado' and new.respondido_en is null then
      new.respondido_en := now();
    end if;
  elsif tg_table_name = 'adopcion_solicitudes' then
    if old.estado = 'enviada' and new.estado in ('en_charla', 'aprobada', 'rechazada') and new.respondida_en is null then
      new.respondida_en := now();
    end if;
  end if;
  return new;
end;
$$;

create trigger estadias_respuesta before update on public.estadias for each row execute function public.marcar_respuesta();
create trigger pedidos_respuesta before update on public.pedidos for each row execute function public.marcar_respuesta();
create trigger adopcion_solicitudes_respuesta before update on public.adopcion_solicitudes for each row execute function public.marcar_respuesta();

create or replace function public.tiempos_respuesta(p_ids uuid[])
returns table (prestador_id uuid, minutos integer, muestras integer)
language sql
stable
security definer
set search_path = public
as $$
  with chats as (
    select m.prestador_id, m.lado, m.creado_en,
      coalesce(m.estadia_id, m.turno_id) as chat,
      lag(m.lado) over (partition by coalesce(m.estadia_id, m.turno_id) order by m.creado_en) as lado_anterior
    from public.mensajes m
    where m.prestador_id = any (p_ids) and m.creado_en > now() - interval '90 days'
  ),
  pedidos_chat as (
    select c.prestador_id, c.creado_en,
      (select min(r.creado_en) from chats r where r.chat = c.chat and r.lado = 'negocio' and r.creado_en > c.creado_en) as respuesta
    from chats c
    where c.lado = 'tutor' and coalesce(c.lado_anterior, 'negocio') = 'negocio'
  ),
  demoras as (
    select prestador_id, least(extract(epoch from (respuesta - creado_en)) / 60, 4320) as minutos
    from pedidos_chat where respuesta is not null
    union all
    select prestador_id, 4320 from pedidos_chat where respuesta is null and creado_en < now() - interval '72 hours'
    union all
    select prestador_id, least(extract(epoch from (respondida_en - creado_en)) / 60, 4320)
    from public.estadias where prestador_id = any (p_ids) and respondida_en is not null and creado_en > now() - interval '90 days'
    union all
    select prestador_id, least(extract(epoch from (respondido_en - creado_en)) / 60, 4320)
    from public.pedidos where prestador_id = any (p_ids) and respondido_en is not null and creado_en > now() - interval '90 days'
    union all
    select a.prestador_id, least(extract(epoch from (s.respondida_en - s.creado_en)) / 60, 4320)
    from public.adopcion_solicitudes s join public.adopciones a on a.id = s.adopcion_id
    where a.prestador_id = any (p_ids) and s.respondida_en is not null and s.creado_en > now() - interval '90 days'
  )
  select prestador_id, round(percentile_cont(0.5) within group (order by minutos))::integer, count(*)::integer
  from demoras
  group by prestador_id
  having count(*) >= 3;
$$;

revoke execute on function public.tiempos_respuesta(uuid[]) from public, anon, authenticated;
grant execute on function public.tiempos_respuesta(uuid[]) to service_role;

create table public.memoriales (
  mascota_id uuid primary key references public.mascotas (id) on delete cascade,
  mensaje text check (char_length(mensaje) <= 1000),
  publico boolean not null default false,
  velas integer not null default 0,
  creado_por uuid references public.usuarios (id) on delete set null,
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now()
);

create index memoriales_publicos_idx on public.memoriales (creado_en desc) where publico;

alter table public.memoriales enable row level security;

create trigger memoriales_actualizado_en before update on public.memoriales for each row execute function public.poner_actualizado_en();

create or replace function public.encender_vela(p_mascota uuid)
returns integer
language sql
security definer
set search_path = public
as $$
  update public.memoriales set velas = velas + 1 where mascota_id = p_mascota and publico returning velas;
$$;

revoke execute on function public.encender_vela(uuid) from public, anon, authenticated;
grant execute on function public.encender_vela(uuid) to service_role;

select tablename, rowsecurity from pg_tables where schemaname = 'public' and tablename = 'memoriales';
