insert into public.lugares (nombre, categoria, descripcion, condiciones, especies, direccion, localidad, provincia, lat, lng, estado, propuesto_por, es_prueba)
select v.nombre, v.categoria, v.descripcion, v.condiciones, v.especies, v.direccion, 'General Alvear', 'Mendoza', v.lat, v.lng, 'aprobado', u.id, true
from (values
  ('Café Demo (prueba)', 'gastronomia', 'Lugar ficticio para probar. Tienen agua para los perros en la vereda.', 'Solo en las mesas de afuera, con correa.', array['perro']::text[], 'Calle Imaginaria 100', -34.976, -67.690),
  ('Plaza Demo (prueba)', 'plaza_parque', 'Lugar ficticio para probar. Plaza con sector cercado para soltar a los perros.', 'Juntá lo que deje tu perro.', array['perro']::text[], 'Calle Imaginaria y Ficticia', -34.972, -67.695),
  ('Hostería Demo (prueba)', 'alojamiento', 'Lugar ficticio para probar. Aceptan perros y gatos en algunas habitaciones.', 'Avisar al reservar. Hasta 2 mascotas.', array['perro', 'gato']::text[], 'Ruta Inventada km 3', -34.985, -67.680)
) as v(nombre, categoria, descripcion, condiciones, especies, direccion, lat, lng)
cross join (select id from public.usuarios where rol = 'admin' order by creado_en limit 1) u
where not exists (select 1 from public.lugares l where l.nombre = v.nombre);

select nombre, categoria, estado from public.lugares where es_prueba order by nombre;
