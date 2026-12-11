alter table public.prestadores add column if not exists puntos_activo boolean not null default false;
alter table public.prestadores add column if not exists puntos_por_mil integer not null default 10 check (puntos_por_mil between 1 and 1000);
alter table public.prestadores add column if not exists valor_punto numeric(10, 2) not null default 1 check (valor_punto > 0);
alter table public.prestadores add column if not exists puntos_minimo_canje integer not null default 100 check (puntos_minimo_canje >= 1);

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
  p.dias_maximos,
  p.es_prueba,
  p.pedidos_online,
  p.retiro_en_local,
  p.envio_a_domicilio,
  p.envio_costo,
  p.envio_gratis_desde,
  p.envio_zona,
  p.pedido_minimo,
  p.puntos_activo,
  p.puntos_por_mil,
  p.valor_punto,
  p.puntos_minimo_canje
from public.prestadores p;

create table public.cupones (
  id uuid primary key default gen_random_uuid(),
  prestador_id uuid not null references public.prestadores (id) on delete cascade,
  codigo text not null check (codigo ~ '^[A-Z0-9_-]{3,20}$'),
  descripcion text check (descripcion is null or char_length(descripcion) <= 200),
  tipo text not null check (tipo in ('porcentaje', 'monto')),
  valor numeric(12, 2) not null check (valor > 0),
  minimo_compra numeric(12, 2) not null default 0 check (minimo_compra >= 0),
  desde date,
  hasta date,
  usos_maximos integer check (usos_maximos is null or usos_maximos >= 1),
  usos_por_cliente integer not null default 1 check (usos_por_cliente between 1 and 100),
  publico boolean not null default false,
  activo boolean not null default true,
  creado_en timestamptz not null default now(),
  check (tipo <> 'porcentaje' or valor <= 90),
  check (desde is null or hasta is null or hasta >= desde),
  unique (prestador_id, codigo)
);

create table public.puntos_movimientos (
  id uuid primary key default gen_random_uuid(),
  prestador_id uuid not null references public.prestadores (id) on delete cascade,
  usuario_id uuid not null references public.usuarios (id) on delete cascade,
  pedido_id uuid references public.pedidos (id) on delete set null,
  tipo text not null check (tipo in ('ganados', 'canjeados', 'devueltos', 'ajuste')),
  puntos integer not null check (puntos <> 0),
  detalle text check (detalle is null or char_length(detalle) <= 200),
  creado_en timestamptz not null default now()
);

create index puntos_usuario_idx on public.puntos_movimientos (usuario_id, prestador_id, creado_en desc);

alter table public.pedidos add column if not exists cupon_id uuid references public.cupones (id) on delete set null;
alter table public.pedidos add column if not exists cupon_codigo text;
alter table public.pedidos add column if not exists descuento_cupon numeric(12, 2) not null default 0;
alter table public.pedidos add column if not exists puntos_usados integer not null default 0;
alter table public.pedidos add column if not exists descuento_puntos numeric(12, 2) not null default 0;
alter table public.pedidos add column if not exists puntos_ganados integer not null default 0;

create index pedidos_cupon_idx on public.pedidos (cupon_id) where cupon_id is not null;

alter table public.cupones enable row level security;
alter table public.puntos_movimientos enable row level security;

create or replace function public.saldo_puntos(p_usuario uuid, p_prestador uuid)
returns integer
language sql
stable
security invoker
set search_path = ''
as $$
  select coalesce(sum(puntos), 0)::integer from public.puntos_movimientos where usuario_id = p_usuario and prestador_id = p_prestador;
$$;

create or replace function public.calcular_descuentos(
  p_usuario uuid,
  p_prestador uuid,
  p_subtotal numeric,
  p_cupon text,
  p_puntos integer
)
returns table (cupon_id uuid, cupon_codigo text, cupon_descripcion text, descuento_cupon numeric, puntos_usados integer, descuento_puntos numeric, saldo integer, puntos_maximos integer)
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_neg public.prestadores;
  v_cupon public.cupones;
  v_hoy date := (now() at time zone 'America/Argentina/Buenos_Aires')::date;
  v_usos integer;
  v_desc numeric := 0;
  v_resto numeric;
  v_saldo integer := 0;
  v_max integer := 0;
begin
  select * into v_neg from public.prestadores where id = p_prestador;
  if p_cupon is not null and btrim(p_cupon) <> '' then
    select * into v_cupon from public.cupones c
    where c.prestador_id = p_prestador and c.codigo = upper(btrim(p_cupon))
    for update;
    if not found or not v_cupon.activo then
      raise exception 'VETE:El cupón % no existe en este comercio', upper(btrim(p_cupon));
    end if;
    if v_cupon.desde is not null and v_hoy < v_cupon.desde then
      raise exception 'VETE:El cupón % todavía no está vigente', v_cupon.codigo;
    end if;
    if v_cupon.hasta is not null and v_hoy > v_cupon.hasta then
      raise exception 'VETE:El cupón % ya venció', v_cupon.codigo;
    end if;
    if p_subtotal < v_cupon.minimo_compra then
      raise exception 'VETE:El cupón % es para compras desde $%', v_cupon.codigo, round(v_cupon.minimo_compra);
    end if;
    if v_cupon.usos_maximos is not null then
      select count(*) into v_usos from public.pedidos where pedidos.cupon_id = v_cupon.id and estado <> 'cancelado';
      if v_usos >= v_cupon.usos_maximos then
        raise exception 'VETE:El cupón % ya se agotó', v_cupon.codigo;
      end if;
    end if;
    select count(*) into v_usos from public.pedidos
    where pedidos.cupon_id = v_cupon.id and usuario_id = p_usuario and estado <> 'cancelado';
    if v_usos >= v_cupon.usos_por_cliente then
      raise exception 'VETE:Ya usaste el cupón % las veces permitidas', v_cupon.codigo;
    end if;
    v_desc := case when v_cupon.tipo = 'porcentaje' then round(p_subtotal * v_cupon.valor / 100, 2) else least(v_cupon.valor, p_subtotal) end;
  end if;

  v_resto := p_subtotal - v_desc;
  if v_neg.puntos_activo and p_usuario is not null then
    perform pg_advisory_xact_lock(hashtext(p_usuario::text || p_prestador::text));
    v_saldo := public.saldo_puntos(p_usuario, p_prestador);
    v_max := least(v_saldo, floor(v_resto / v_neg.valor_punto)::integer);
    if v_max < v_neg.puntos_minimo_canje then
      v_max := 0;
    end if;
  end if;
  if coalesce(p_puntos, 0) > 0 then
    if not v_neg.puntos_activo then
      raise exception 'VETE:Este comercio no tiene programa de puntos';
    end if;
    if p_puntos < v_neg.puntos_minimo_canje then
      raise exception 'VETE:Se canjean desde % puntos', v_neg.puntos_minimo_canje;
    end if;
    if v_max = 0 then
      raise exception 'VETE:No te alcanzan los puntos para canjear en este pedido';
    end if;
    if p_puntos > v_max then
      raise exception 'VETE:En este pedido podés usar hasta % puntos', v_max;
    end if;
  end if;

  return query select
    v_cupon.id, v_cupon.codigo, v_cupon.descripcion, v_desc,
    coalesce(p_puntos, 0), round(coalesce(p_puntos, 0) * v_neg.valor_punto, 2),
    v_saldo, v_max;
end;
$$;

drop function if exists public.crear_pedido(uuid, uuid, jsonb, text, text, text, text, numeric);

create or replace function public.crear_pedido(
  p_usuario uuid,
  p_prestador uuid,
  p_items jsonb,
  p_entrega text,
  p_direccion text,
  p_telefono text,
  p_nota text,
  p_total_esperado numeric,
  p_cupon text default null,
  p_puntos integer default 0
)
returns uuid
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_neg public.prestadores;
  v_item record;
  v_prod record;
  v_desc record;
  v_nombre text;
  v_pedido uuid;
  v_precio numeric;
  v_subtotal numeric := 0;
  v_envio numeric := 0;
  v_total numeric;
  v_hoy date := (now() at time zone 'America/Argentina/Buenos_Aires')::date;
begin
  select * into v_neg from public.prestadores where id = p_prestador and estado = 'aprobado' and pedidos_online;
  if not found then
    raise exception 'VETE:Este comercio no toma pedidos online';
  end if;
  if p_entrega = 'retiro' and not v_neg.retiro_en_local then
    raise exception 'VETE:Este comercio no tiene retiro en el local';
  end if;
  if p_entrega = 'envio' and not v_neg.envio_a_domicilio then
    raise exception 'VETE:Este comercio no hace envíos';
  end if;
  if jsonb_typeof(p_items) <> 'array' or jsonb_array_length(p_items) = 0 then
    raise exception 'VETE:El carrito está vacío';
  end if;

  insert into public.pedidos (prestador_id, usuario_id, entrega, direccion, telefono, nota)
  values (p_prestador, p_usuario, p_entrega, p_direccion, p_telefono, p_nota)
  returning id into v_pedido;

  for v_item in
    select (e ->> 'producto_id')::uuid as producto_id, sum((e ->> 'cantidad')::int)::int as cantidad
    from jsonb_array_elements(p_items) e
    group by 1
  loop
    if v_item.cantidad < 1 or v_item.cantidad > 99 then
      raise exception 'VETE:Cantidad inválida';
    end if;
    update public.productos
    set stock = case when stock is null then null else stock - v_item.cantidad end
    where id = v_item.producto_id
      and prestador_id = p_prestador
      and activo
      and (stock is null or stock >= v_item.cantidad)
    returning nombre, marca, precio, precio_oferta, oferta_hasta into v_prod;
    if not found then
      select nombre into v_nombre from public.productos where id = v_item.producto_id and prestador_id = p_prestador;
      raise exception 'VETE:No hay stock suficiente de %', coalesce(v_nombre, 'un producto');
    end if;
    v_precio := case
      when v_prod.precio_oferta is not null and (v_prod.oferta_hasta is null or v_prod.oferta_hasta >= v_hoy)
      then v_prod.precio_oferta
      else v_prod.precio
    end;
    insert into public.pedido_items (pedido_id, producto_id, nombre, marca, precio_unitario, cantidad, subtotal)
    values (v_pedido, v_item.producto_id, v_prod.nombre, v_prod.marca, v_precio, v_item.cantidad, v_precio * v_item.cantidad);
    v_subtotal := v_subtotal + v_precio * v_item.cantidad;
  end loop;

  if v_subtotal < v_neg.pedido_minimo then
    raise exception 'VETE:El pedido mínimo de este comercio es de $%', round(v_neg.pedido_minimo);
  end if;
  if p_entrega = 'envio' then
    v_envio := case when v_neg.envio_gratis_desde is not null and v_subtotal >= v_neg.envio_gratis_desde then 0 else v_neg.envio_costo end;
  end if;

  select * into v_desc from public.calcular_descuentos(p_usuario, p_prestador, v_subtotal, p_cupon, p_puntos);
  v_total := v_subtotal - v_desc.descuento_cupon - v_desc.descuento_puntos + v_envio;

  if p_total_esperado is not null and abs(p_total_esperado - v_total) > 0.5 then
    raise exception 'VETE:Cambiaron los precios. Revisá el carrito: el total ahora es $%', round(v_total);
  end if;

  update public.pedidos
  set subtotal = v_subtotal,
      envio_costo = v_envio,
      cupon_id = v_desc.cupon_id,
      cupon_codigo = v_desc.cupon_codigo,
      descuento_cupon = v_desc.descuento_cupon,
      puntos_usados = v_desc.puntos_usados,
      descuento_puntos = v_desc.descuento_puntos,
      total = v_total
  where id = v_pedido;

  if v_desc.puntos_usados > 0 then
    insert into public.puntos_movimientos (prestador_id, usuario_id, pedido_id, tipo, puntos, detalle)
    values (p_prestador, p_usuario, v_pedido, 'canjeados', -v_desc.puntos_usados, 'Canje en un pedido');
  end if;
  return v_pedido;
end;
$$;

create or replace function public.cancelar_pedido(p_pedido uuid, p_por text, p_motivo text)
returns boolean
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_ped public.pedidos;
begin
  update public.pedidos
  set estado = 'cancelado', cancelado_por = p_por, motivo_cancelacion = p_motivo
  where id = p_pedido and estado in ('nuevo', 'confirmado', 'listo')
  returning * into v_ped;
  if not found then
    return false;
  end if;
  update public.productos pr
  set stock = pr.stock + i.cantidad
  from public.pedido_items i
  where i.pedido_id = p_pedido and pr.id = i.producto_id and pr.stock is not null;
  if v_ped.puntos_usados > 0 and v_ped.usuario_id is not null then
    insert into public.puntos_movimientos (prestador_id, usuario_id, pedido_id, tipo, puntos, detalle)
    values (v_ped.prestador_id, v_ped.usuario_id, p_pedido, 'devueltos', v_ped.puntos_usados, 'Pedido cancelado');
  end if;
  return true;
end;
$$;

create or replace function public.acreditar_puntos(p_pedido uuid)
returns integer
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_ped public.pedidos;
  v_neg public.prestadores;
  v_puntos integer;
begin
  select * into v_ped from public.pedidos where id = p_pedido and estado = 'entregado' and puntos_ganados = 0 for update;
  if not found or v_ped.usuario_id is null then
    return 0;
  end if;
  select * into v_neg from public.prestadores where id = v_ped.prestador_id;
  if not v_neg.puntos_activo then
    return 0;
  end if;
  v_puntos := floor((v_ped.subtotal - v_ped.descuento_cupon - v_ped.descuento_puntos) / 1000 * v_neg.puntos_por_mil)::integer;
  if v_puntos <= 0 then
    return 0;
  end if;
  update public.pedidos set puntos_ganados = v_puntos where id = p_pedido;
  insert into public.puntos_movimientos (prestador_id, usuario_id, pedido_id, tipo, puntos, detalle)
  values (v_ped.prestador_id, v_ped.usuario_id, p_pedido, 'ganados', v_puntos, 'Pedido #' || v_ped.numero);
  return v_puntos;
end;
$$;

revoke execute on function public.saldo_puntos(uuid, uuid) from public, anon, authenticated;
grant execute on function public.saldo_puntos(uuid, uuid) to service_role;
revoke execute on function public.calcular_descuentos(uuid, uuid, numeric, text, integer) from public, anon, authenticated;
grant execute on function public.calcular_descuentos(uuid, uuid, numeric, text, integer) to service_role;
revoke execute on function public.crear_pedido(uuid, uuid, jsonb, text, text, text, text, numeric, text, integer) from public, anon, authenticated;
grant execute on function public.crear_pedido(uuid, uuid, jsonb, text, text, text, text, numeric, text, integer) to service_role;
revoke execute on function public.acreditar_puntos(uuid) from public, anon, authenticated;
grant execute on function public.acreditar_puntos(uuid) to service_role;

select tablename, rowsecurity from pg_tables where schemaname = 'public' and tablename in ('cupones', 'puntos_movimientos');
