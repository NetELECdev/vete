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
  p.actualizado_en
from public.prestadores p;

revoke all on public.prestadores_vista from anon, authenticated;
grant select on public.prestadores_vista to service_role;

select id, nombre, lat, lng, estado from public.prestadores_vista;
