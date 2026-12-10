alter table public.prestadores add column turnos_online boolean not null default false;
alter table public.prestadores add column anticipacion_horas integer not null default 2 check (anticipacion_horas between 0 and 168);
alter table public.prestadores add column dias_maximos integer not null default 30 check (dias_maximos between 1 and 90);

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
  p.dias_maximos
from public.prestadores p;

revoke all on public.prestadores_vista from anon, authenticated;
grant select on public.prestadores_vista to service_role;

select id, nombre, turnos_online, anticipacion_horas, dias_maximos from public.prestadores_vista;
