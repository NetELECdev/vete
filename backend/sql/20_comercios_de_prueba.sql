select id, email, rol from public.usuarios where rol = 'admin' order by creado_en limit 1;

insert into public.prestadores (tipo, nombre, descripcion, direccion, localidad, provincia, ubicacion, estado, es_prueba, creado_por)
select 'petshop', v.nombre, 'Comercio ficticio para pruebas. No es un negocio real.', v.direccion, 'General Alvear', 'Mendoza',
  extensions.st_setsrid(extensions.st_makepoint(v.lng, v.lat), 4326)::extensions.geography, 'aprobado', true, u.id
from (values
  ('Pet Shop Demo Uno (prueba)', 'Calle Ficticia 100', -34.975::float8, -67.690::float8),
  ('Alimentos Demo Dos (prueba)', 'Calle Inventada 250', -34.965::float8, -67.702::float8)
) as v(nombre, direccion, lat, lng)
cross join (select id from public.usuarios where rol = 'admin' order by creado_en limit 1) u
where not exists (select 1 from public.prestadores p where p.nombre = v.nombre);

insert into public.prestador_miembros (prestador_id, usuario_id, rol)
select p.id, p.creado_por, 'titular'
from public.prestadores p
where p.es_prueba and p.creado_por is not null
on conflict (prestador_id, usuario_id) do nothing;

insert into public.productos (prestador_id, sku, nombre, marca, categoria, especie, etapa, presentacion_kg, proteina_pct, grasa_pct, precio, precio_oferta, oferta_hasta, stock)
select p.id, v.sku, v.nombre, v.marca, v.categoria, v.especie, v.etapa, v.kg, v.prot, v.grasa, v.precio, v.oferta, v.hasta, v.stock
from (values
  ('Pet Shop Demo Uno (prueba)', 'D1-001', 'Alimento perro adulto 15 kg', 'Marca Demo A', 'alimento', 'perro', 'adulto', 15.0, 24.0, 12.0, 52000.0, null::numeric, null::date, 8),
  ('Pet Shop Demo Uno (prueba)', 'D1-002', 'Alimento perro cachorro 7,5 kg', 'Marca Demo A', 'alimento', 'perro', 'cachorro', 7.5, 30.0, 16.0, 33000.0, 29500.0, current_date + 15, 5),
  ('Pet Shop Demo Uno (prueba)', 'D1-003', 'Alimento gato adulto 7,5 kg', 'Marca Demo B', 'alimento', 'gato', 'adulto', 7.5, 32.0, 14.0, 41000.0, null, null, 4),
  ('Pet Shop Demo Uno (prueba)', 'D1-004', 'Pipeta antipulgas perro 10-20 kg', 'Marca Demo C', 'farmacia', 'perro', null, null, null, null, 9500.0, null, null, 20),
  ('Pet Shop Demo Uno (prueba)', 'D1-005', 'Pelota de goma', null, 'juguetes', 'perro', null, null, null, null, 3500.0, null, null, 0),
  ('Alimentos Demo Dos (prueba)', 'D2-001', 'Alimento perro adulto 20 kg', 'Marca Demo D', 'alimento', 'perro', 'adulto', 20.0, 21.0, 10.0, 58000.0, null, null, 12),
  ('Alimentos Demo Dos (prueba)', 'D2-002', 'Alimento perro senior 15 kg', 'Marca Demo B', 'alimento', 'perro', 'senior', 15.0, 26.0, 9.0, 61000.0, 55000.0, current_date + 7, 3),
  ('Alimentos Demo Dos (prueba)', 'D2-003', 'Alimento gato castrado 10 kg', 'Marca Demo D', 'alimento', 'gato', 'adulto', 10.0, 34.0, 11.0, 49000.0, null, null, 6),
  ('Alimentos Demo Dos (prueba)', 'D2-004', 'Snack dental perro x 7', 'Marca Demo C', 'snacks', 'perro', 'adulto', 0.18, null, null, 4200.0, null, null, 15),
  ('Alimentos Demo Dos (prueba)', 'D2-005', 'Piedras sanitarias 4 kg', null, 'higiene', 'gato', null, null, null, null, 6800.0, null, null, null)
) as v(negocio, sku, nombre, marca, categoria, especie, etapa, kg, prot, grasa, precio, oferta, hasta, stock)
join public.prestadores p on p.nombre = v.negocio and p.es_prueba
on conflict (prestador_id, sku) do nothing;

select p.nombre, p.estado, p.es_prueba, count(pr.id) as productos
from public.prestadores p
left join public.productos pr on pr.prestador_id = p.id
where p.es_prueba
group by p.nombre, p.estado, p.es_prueba;
