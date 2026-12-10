create or replace function public.buscar_prestadores_publicos(
  p_texto text default null,
  p_tipo text default null,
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
  distancia_km double precision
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
    end
  from public.prestadores p
  cross join origen o
  where p.estado = 'aprobado'
    and (p_tipo is null or p.tipo = p_tipo)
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

revoke execute on function public.buscar_prestadores_publicos(text, text, double precision, double precision, double precision, integer, integer) from public, anon, authenticated;
grant execute on function public.buscar_prestadores_publicos(text, text, double precision, double precision, double precision, integer, integer) to service_role;

select nombre, localidad, distancia_km from public.buscar_prestadores_publicos(null, null, -34.97, -67.69, 50, 10, 0);
