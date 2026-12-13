insert into public.prestadores (tipo, nombre, descripcion, direccion, localidad, provincia, ubicacion, estado, es_prueba, creado_por)
select 'refugio', 'Refugio Demo Cuatro (prueba)', 'Refugio ficticio para probar adopciones. No es un refugio real y sus animales no existen.',
  'Calle Imaginaria 400', 'General Alvear', 'Mendoza',
  extensions.st_setsrid(extensions.st_makepoint(-67.69, -34.975), 4326)::extensions.geography, 'aprobado', true, u.id
from (select id from public.usuarios where rol = 'admin' order by creado_en limit 1) u
where not exists (select 1 from public.prestadores p where p.nombre = 'Refugio Demo Cuatro (prueba)');

insert into public.prestador_miembros (prestador_id, usuario_id, rol)
select p.id, p.creado_por, 'titular'
from public.prestadores p
where p.es_prueba and p.creado_por is not null
on conflict (prestador_id, usuario_id) do nothing;

insert into public.adopciones (prestador_id, nombre, especie, sexo, tamano, fecha_nacimiento, castrada, vacunada, desparasitada, descripcion, requisitos, creado_por)
select p.id, v.nombre, v.especie, v.sexo, v.tamano, (current_date - v.dias)::date, v.castrada, true, true, v.descripcion, v.requisitos, p.creado_por
from (values
  ('Lucero (prueba)', 'perro', 'macho', 'mediano', 900, true, 'Animal ficticio. Tranquilo, se lleva bien con otros perros y le encanta pasear.', 'Patio cerrado. Visita previa.'),
  ('Mora (prueba)', 'gato', 'hembra', 'chico', 400, true, 'Animal ficticio. Curiosa y mimosa, ideal para departamento.', 'Ventanas con red.'),
  ('Tango (prueba)', 'perro', 'macho', 'grande', 200, false, 'Animal ficticio. Cachorro con mucha energía, necesita espacio y paciencia.', 'Compromiso de castración a los 6 meses.')
) as v(nombre, especie, sexo, tamano, dias, castrada, descripcion, requisitos)
join public.prestadores p on p.nombre = 'Refugio Demo Cuatro (prueba)'
where not exists (select 1 from public.adopciones a where a.prestador_id = p.id and a.nombre = v.nombre);

select p.nombre as refugio, a.nombre, a.especie, a.tamano, a.estado
from public.adopciones a join public.prestadores p on p.id = a.prestador_id
where p.nombre = 'Refugio Demo Cuatro (prueba)';
