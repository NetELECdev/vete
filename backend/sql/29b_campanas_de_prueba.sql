insert into public.campanas (prestador_id, titulo, tipo, descripcion, necesita, lugar, hasta, creado_por)
select p.id, v.titulo, v.tipo, v.descripcion, v.necesita, v.lugar, current_date + v.dias, p.creado_por
from (values
  ('Mantas para el invierno (prueba)', 'insumos', 'Campaña ficticia para probar Vete. No hay que llevar nada a ningún lado.', 'Mantas, toallas viejas, alimento seco para adultos.', 'Calle Imaginaria 400, General Alvear', 30),
  ('Paseadores voluntarios (prueba)', 'voluntariado', 'Campaña ficticia para probar Vete. Buscamos gente que saque a pasear a los perros los sábados.', 'Dos horas los sábados a la mañana.', 'Calle Imaginaria 400, General Alvear', 60)
) as v(titulo, tipo, descripcion, necesita, lugar, dias)
join public.prestadores p on p.nombre = 'Refugio Demo Cuatro (prueba)'
where not exists (select 1 from public.campanas c where c.prestador_id = p.id and c.titulo = v.titulo);

select p.nombre as refugio, c.titulo, c.tipo, c.estado, c.hasta
from public.campanas c join public.prestadores p on p.id = c.prestador_id
where p.es_prueba;
