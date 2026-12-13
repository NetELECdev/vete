alter table public.prestadores add column if not exists especies_aceptadas text[] not null default '{}';
alter table public.prestadores add column if not exists tamanos_aceptados text[] not null default '{}';
alter table public.prestadores add column if not exists a_domicilio boolean not null default false;
alter table public.prestadores add column if not exists zona_km numeric(5, 1) check (zona_km is null or zona_km between 0.5 and 100);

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
  p.es_prueba,
  p.pedidos_online,
  p.retiro_en_local,
  p.envio_a_domicilio,
  p.envio_costo,
  p.envio_gratis_desde,
  p.envio_zona,
  p.pedido_minimo,
  p.puntos_activo,
  p.puntos_por_mil,
  p.valor_punto,
  p.puntos_minimo_canje,
  p.especies_aceptadas,
  p.tamanos_aceptados,
  p.a_domicilio,
  p.zona_km
from public.prestadores p;

alter table public.servicios add column if not exists modalidad text not null default 'turno' check (modalidad in ('turno', 'estadia'));
alter table public.servicios add column if not exists unidad_precio text not null default 'servicio' check (unidad_precio in ('servicio', 'hora', 'noche', 'dia'));
alter table public.servicios add column if not exists capacidad integer check (capacidad is null or capacidad between 1 and 200);

create table public.estadias (
  id uuid primary key default gen_random_uuid(),
  prestador_id uuid not null references public.prestadores (id) on delete cascade,
  servicio_id uuid references public.servicios (id) on delete set null,
  mascota_id uuid not null references public.mascotas (id) on delete cascade,
  usuario_id uuid references public.usuarios (id) on delete set null,
  desde date not null,
  hasta date not null,
  unidades integer not null check (unidades between 1 and 90),
  precio_unitario numeric(12, 2),
  precio_total numeric(12, 2),
  estado text not null default 'pedida' check (estado in ('pedida', 'confirmada', 'rechazada', 'cancelada', 'finalizada')),
  notas text check (notas is null or char_length(notas) <= 1000),
  respuesta text check (respuesta is null or char_length(respuesta) <= 500),
  cancelada_por text check (cancelada_por is null or cancelada_por in ('tutor', 'negocio')),
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now(),
  check (hasta >= desde)
);

create index estadias_prestador_idx on public.estadias (prestador_id, estado, desde);
create index estadias_servicio_idx on public.estadias (servicio_id, desde, hasta) where estado = 'confirmada';
create index estadias_usuario_idx on public.estadias (usuario_id, desde desc);

alter table public.estadias enable row level security;

create trigger estadias_actualizado_en before update on public.estadias for each row execute function public.poner_actualizado_en();

create or replace function public.cupo_estadia(p_servicio uuid, p_desde date, p_hasta date, p_excluir uuid default null)
returns integer
language plpgsql
stable
security invoker
set search_path = ''
as $$
declare
  v_serv public.servicios;
  v_ultimo date;
  v_max integer;
begin
  select * into v_serv from public.servicios where id = p_servicio;
  if not found or v_serv.capacidad is null then
    return null;
  end if;
  v_ultimo := case when v_serv.unidad_precio = 'noche' then p_hasta - 1 else p_hasta end;
  select coalesce(max(ocupados), 0) into v_max
  from (
    select d::date as dia, count(e.id) as ocupados
    from generate_series(p_desde, v_ultimo, interval '1 day') d
    left join public.estadias e
      on e.servicio_id = p_servicio
     and e.estado = 'confirmada'
     and (p_excluir is null or e.id <> p_excluir)
     and d::date >= e.desde
     and d::date <= case when v_serv.unidad_precio = 'noche' then e.hasta - 1 else e.hasta end
    group by d
  ) x;
  return v_serv.capacidad - v_max;
end;
$$;

create or replace function public.confirmar_estadia(p_estadia uuid, p_respuesta text)
returns boolean
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_est public.estadias;
  v_libres integer;
begin
  select * into v_est from public.estadias where id = p_estadia and estado = 'pedida' for update;
  if not found then
    return false;
  end if;
  perform pg_advisory_xact_lock(hashtext(coalesce(v_est.servicio_id::text, v_est.id::text)));
  if v_est.servicio_id is not null then
    v_libres := public.cupo_estadia(v_est.servicio_id, v_est.desde, v_est.hasta, v_est.id);
    if v_libres is not null and v_libres < 1 then
      raise exception 'VETE:No hay cupo para esas fechas. Rechazala o liberá un lugar';
    end if;
  end if;
  update public.estadias set estado = 'confirmada', respuesta = p_respuesta where id = p_estadia;
  return true;
end;
$$;

drop function if exists public.buscar_prestadores_publicos(text, text, double precision, double precision, double precision, integer, integer);

create or replace function public.buscar_prestadores_publicos(
  p_texto text default null,
  p_tipos text[] default null,
  p_lat double precision default null,
  p_lng double precision default null,
  p_radio_km double precision default null,
  p_limite integer default 30,
  p_desde integer default 0
)
returns table (
  id uuid,
  tipo text,
  nombre text,
  descripcion text,
  telefono text,
  direccion text,
  localidad text,
  provincia text,
  lat double precision,
  lng double precision,
  logo_url text,
  distancia_km double precision,
  a_domicilio boolean,
  zona_km double precision,
  llega boolean
)
language sql
stable
security invoker
set search_path = ''
as $$
  with origen as (
    select case
      when p_lat is not null and p_lng is not null
      then extensions.st_setsrid(extensions.st_makepoint(p_lng, p_lat), 4326)::extensions.geography
    end as punto
  )
  select
    p.id,
    p.tipo,
    p.nombre,
    p.descripcion,
    p.telefono,
    p.direccion,
    p.localidad,
    p.provincia,
    extensions.st_y(p.ubicacion::extensions.geometry),
    extensions.st_x(p.ubicacion::extensions.geometry),
    p.logo_url,
    case
      when o.punto is not null and p.ubicacion is not null
      then round((extensions.st_distance(p.ubicacion, o.punto) / 1000)::numeric, 2)::double precision
    end,
    p.a_domicilio,
    p.zona_km::double precision,
    p.a_domicilio and p.zona_km is not null and o.punto is not null and p.ubicacion is not null
      and extensions.st_dwithin(p.ubicacion, o.punto, p.zona_km * 1000)
  from public.prestadores p
  cross join origen o
  where p.estado = 'aprobado'
    and (p_tipos is null or p.tipo = any(p_tipos))
    and (
      p_texto is null
      or extensions.unaccent(p.nombre || ' ' || coalesce(p.localidad, '')) ilike '%' || replace(replace(replace(extensions.unaccent(p_texto), '\', '\\'), '%', '\%'), '_', '\_') || '%'
    )
    and (
      p_radio_km is null
      or o.punto is null
      or extensions.st_dwithin(p.ubicacion, o.punto, p_radio_km * 1000)
    )
  order by
    case when o.punto is not null and p.ubicacion is not null then extensions.st_distance(p.ubicacion, o.punto) end nulls last,
    p.nombre
  limit least(greatest(coalesce(p_limite, 30), 1), 50)
  offset greatest(coalesce(p_desde, 0), 0);
$$;

revoke execute on function public.buscar_prestadores_publicos(text, text[], double precision, double precision, double precision, integer, integer) from public, anon, authenticated;
grant execute on function public.buscar_prestadores_publicos(text, text[], double precision, double precision, double precision, integer, integer) to service_role;
revoke execute on function public.cupo_estadia(uuid, date, date, uuid) from public, anon, authenticated;
grant execute on function public.cupo_estadia(uuid, date, date, uuid) to service_role;
revoke execute on function public.confirmar_estadia(uuid, text) from public, anon, authenticated;
grant execute on function public.confirmar_estadia(uuid, text) to service_role;

select nombre, distancia_km, llega from public.buscar_prestadores_publicos(null, array['petshop'], -34.97, -67.69, 50, 10, 0);
