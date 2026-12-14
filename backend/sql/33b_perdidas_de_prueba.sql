insert into public.perdidas (usuario_id, tipo, especie, nombre, sexo, tamano, color, descripcion, zona, lat, lng, ocurrido_el, es_prueba)
select u.id, v.tipo, v.especie, v.nombre, v.sexo, v.tamano, v.color, v.descripcion, v.zona, v.lat, v.lng, current_date - v.dias, true
from (values
  ('perdida', 'perro', 'Firulete (prueba)', 'macho', 'mediano', 'Marrón con pecho blanco', 'Aviso ficticio para probar. Tenía collar rojo y es muy amistoso.', 'Centro, General Alvear', -34.977, -67.692, 2),
  ('encontrada', 'gato', null, 'hembra', 'chico', 'Gris atigrada', 'Aviso ficticio para probar. Apareció en un patio, está bien y la estamos cuidando.', 'Barrio Norte, General Alvear', -34.968, -67.688, 1)
) as v(tipo, especie, nombre, sexo, tamano, color, descripcion, zona, lat, lng, dias)
cross join (select id from public.usuarios where rol = 'admin' order by creado_en limit 1) u
where not exists (select 1 from public.perdidas p where p.es_prueba and p.descripcion = v.descripcion);

select tipo, especie, nombre, zona, estado from public.perdidas where es_prueba order by tipo;
