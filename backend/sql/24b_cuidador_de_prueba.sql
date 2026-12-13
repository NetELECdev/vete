insert into public.prestadores (tipo, nombre, descripcion, direccion, localidad, provincia, ubicacion, estado, es_prueba, creado_por,
  especies_aceptadas, tamanos_aceptados, a_domicilio, zona_km, turnos_online, horario)
select 'guarderia', 'Cuidados Demo Tres (prueba)', 'Cuidador ficticio para pruebas: alojamiento, guardería de día y paseos. No es un negocio real.',
  'Calle Imaginaria 300', 'General Alvear', 'Mendoza',
  extensions.st_setsrid(extensions.st_makepoint(-67.695, -34.972), 4326)::extensions.geography, 'aprobado', true, u.id,
  array['perro', 'gato'], array['chico', 'mediano', 'grande'], true, 5,
  true, '{"lun":[["08:00","19:00"]],"mar":[["08:00","19:00"]],"mie":[["08:00","19:00"]],"jue":[["08:00","19:00"]],"vie":[["08:00","19:00"]],"sab":[["09:00","13:00"]]}'::jsonb
from (select id from public.usuarios where rol = 'admin' order by creado_en limit 1) u
where not exists (select 1 from public.prestadores p where p.nombre = 'Cuidados Demo Tres (prueba)');

insert into public.prestador_miembros (prestador_id, usuario_id, rol)
select p.id, p.creado_por, 'titular'
from public.prestadores p
where p.es_prueba and p.creado_por is not null
on conflict (prestador_id, usuario_id) do nothing;

insert into public.servicios (prestador_id, nombre, descripcion, duracion_min, precio, modalidad, unidad_precio, capacidad)
select p.id, v.nombre, v.descripcion, v.duracion, v.precio, v.modalidad, v.unidad, v.capacidad
from (values
  ('Alojamiento', 'Se queda a dormir. Incluye 2 paseos por día.', 30, 15000.0, 'estadia', 'noche', 3),
  ('Guardería de día', 'De 8 a 19, con juegos y descanso.', 30, 9000.0, 'estadia', 'dia', 5),
  ('Paseo de 1 hora', 'Lo buscamos por tu casa dentro de los 5 km.', 60, 6000.0, 'turno', 'hora', null::integer)
) as v(nombre, descripcion, duracion, precio, modalidad, unidad, capacidad)
join public.prestadores p on p.nombre = 'Cuidados Demo Tres (prueba)'
where not exists (select 1 from public.servicios s where s.prestador_id = p.id and s.nombre = v.nombre);

select p.nombre, s.nombre as servicio, s.modalidad, s.unidad_precio, s.capacidad, s.precio
from public.prestadores p join public.servicios s on s.prestador_id = p.id
where p.nombre = 'Cuidados Demo Tres (prueba)';
