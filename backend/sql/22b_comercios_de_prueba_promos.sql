update public.prestadores
set puntos_activo = true, puntos_por_mil = 10, valor_punto = 2, puntos_minimo_canje = 50
where es_prueba;

insert into public.cupones (prestador_id, codigo, descripcion, tipo, valor, minimo_compra, hasta, usos_por_cliente, publico)
select p.id, v.codigo, v.descripcion, v.tipo, v.valor, v.minimo, current_date + 30, 1, v.publico
from (values
  ('Pet Shop Demo Uno (prueba)', 'PRUEBA10', '10% de descuento (cupón de prueba)', 'porcentaje', 10.0, 0.0, true),
  ('Alimentos Demo Dos (prueba)', 'PRUEBA5000', '$5.000 menos en compras desde $40.000 (cupón de prueba)', 'monto', 5000.0, 40000.0, true)
) as v(negocio, codigo, descripcion, tipo, valor, minimo, publico)
join public.prestadores p on p.nombre = v.negocio and p.es_prueba
on conflict (prestador_id, codigo) do nothing;

select p.nombre, p.puntos_activo, c.codigo, c.tipo, c.valor, c.hasta
from public.prestadores p
left join public.cupones c on c.prestador_id = p.id
where p.es_prueba;
