alter table public.prestadores
  add column if not exists modulos text[] not null default '{}';

update public.prestadores p
set modulos = array_remove(array[
  case when exists (select 1 from public.turnos x where x.prestador_id = p.id) then 'agenda' end,
  case when exists (select 1 from public.servicios x where x.prestador_id = p.id and x.modalidad = 'estadia') then 'estadias' end,
  case when exists (select 1 from public.productos x where x.prestador_id = p.id) then 'productos' end,
  case when exists (select 1 from public.caja_sesiones x where x.prestador_id = p.id) then 'caja' end,
  case when exists (select 1 from public.adopciones x where x.prestador_id = p.id) then 'adopciones' end,
  case when exists (select 1 from public.campanas x where x.prestador_id = p.id) then 'campanas' end,
  case when exists (select 1 from public.contenidos x where x.prestador_id = p.id) then 'contenidos' end,
  case when (select count(*) from public.prestador_miembros x where x.prestador_id = p.id and x.activo) > 1 then 'equipo' end
], null);

select tipo, nombre, modulos from public.prestadores order by tipo, nombre;
