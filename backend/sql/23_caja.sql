alter table public.prestadores add column if not exists ultimo_comprobante bigint not null default 0;

create table public.caja_sesiones (
  id uuid primary key default gen_random_uuid(),
  prestador_id uuid not null references public.prestadores (id) on delete cascade,
  abierta_por uuid references public.usuarios (id) on delete set null,
  abierta_en timestamptz not null default now(),
  monto_inicial numeric(12, 2) not null default 0 check (monto_inicial >= 0),
  cerrada_por uuid references public.usuarios (id) on delete set null,
  cerrada_en timestamptz,
  efectivo_esperado numeric(12, 2),
  monto_contado numeric(12, 2) check (monto_contado is null or monto_contado >= 0),
  notas text check (notas is null or char_length(notas) <= 500)
);

create unique index caja_una_abierta_idx on public.caja_sesiones (prestador_id) where cerrada_en is null;
create index caja_sesiones_prestador_idx on public.caja_sesiones (prestador_id, abierta_en desc);

create table public.ventas (
  id uuid primary key default gen_random_uuid(),
  prestador_id uuid not null references public.prestadores (id) on delete cascade,
  numero bigint not null,
  caja_id uuid references public.caja_sesiones (id) on delete set null,
  origen text not null check (origen in ('mostrador', 'pedido')),
  pedido_id uuid unique references public.pedidos (id) on delete set null,
  cliente_nombre text check (cliente_nombre is null or char_length(cliente_nombre) <= 120),
  cliente_usuario_id uuid references public.usuarios (id) on delete set null,
  subtotal numeric(12, 2) not null,
  descuento numeric(12, 2) not null default 0 check (descuento >= 0),
  total numeric(12, 2) not null check (total >= 0),
  medio_pago text not null check (medio_pago in ('efectivo', 'debito', 'credito', 'transferencia', 'mercadopago', 'otro')),
  estado text not null default 'emitida' check (estado in ('emitida', 'anulada')),
  motivo_anulacion text check (motivo_anulacion is null or char_length(motivo_anulacion) <= 300),
  anulada_por uuid references public.usuarios (id) on delete set null,
  anulada_en timestamptz,
  creado_por uuid references public.usuarios (id) on delete set null,
  creado_en timestamptz not null default now(),
  unique (prestador_id, numero)
);

create table public.venta_items (
  id uuid primary key default gen_random_uuid(),
  venta_id uuid not null references public.ventas (id) on delete cascade,
  producto_id uuid references public.productos (id) on delete set null,
  servicio_id uuid references public.servicios (id) on delete set null,
  descripcion text not null check (char_length(descripcion) between 1 and 160),
  cantidad integer not null check (cantidad between 1 and 999),
  precio_unitario numeric(12, 2) not null check (precio_unitario >= 0),
  subtotal numeric(12, 2) not null
);

create table public.caja_movimientos (
  id uuid primary key default gen_random_uuid(),
  caja_id uuid not null references public.caja_sesiones (id) on delete cascade,
  tipo text not null check (tipo in ('ingreso', 'egreso')),
  monto numeric(12, 2) not null check (monto > 0),
  detalle text not null check (char_length(detalle) between 2 and 200),
  creado_por uuid references public.usuarios (id) on delete set null,
  creado_en timestamptz not null default now()
);

create index ventas_prestador_idx on public.ventas (prestador_id, creado_en desc);
create index ventas_caja_idx on public.ventas (caja_id);
create index venta_items_venta_idx on public.venta_items (venta_id);
create index caja_movimientos_caja_idx on public.caja_movimientos (caja_id);

alter table public.caja_sesiones enable row level security;
alter table public.ventas enable row level security;
alter table public.venta_items enable row level security;
alter table public.caja_movimientos enable row level security;

create or replace function public.registrar_venta(
  p_prestador uuid,
  p_usuario uuid,
  p_items jsonb,
  p_descuento numeric,
  p_medio text,
  p_cliente text
)
returns uuid
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_caja uuid;
  v_numero bigint;
  v_venta uuid;
  v_item jsonb;
  v_cant integer;
  v_precio numeric;
  v_desc text;
  v_prod uuid;
  v_serv uuid;
  v_nombre text;
  v_subtotal numeric := 0;
begin
  select id into v_caja from public.caja_sesiones where prestador_id = p_prestador and cerrada_en is null;
  if not found then
    raise exception 'VETE:Primero abrí la caja';
  end if;
  if jsonb_typeof(p_items) <> 'array' or jsonb_array_length(p_items) = 0 then
    raise exception 'VETE:La venta no tiene ítems';
  end if;

  update public.prestadores set ultimo_comprobante = ultimo_comprobante + 1 where id = p_prestador returning ultimo_comprobante into v_numero;

  insert into public.ventas (prestador_id, numero, caja_id, origen, cliente_nombre, subtotal, descuento, total, medio_pago, creado_por)
  values (p_prestador, v_numero, v_caja, 'mostrador', nullif(btrim(p_cliente), ''), 0, 0, 0, p_medio, p_usuario)
  returning id into v_venta;

  for v_item in select * from jsonb_array_elements(p_items) loop
    v_cant := (v_item ->> 'cantidad')::integer;
    v_precio := round((v_item ->> 'precio_unitario')::numeric, 2);
    v_desc := btrim(coalesce(v_item ->> 'descripcion', ''));
    v_prod := nullif(v_item ->> 'producto_id', '')::uuid;
    v_serv := nullif(v_item ->> 'servicio_id', '')::uuid;
    if v_cant is null or v_cant < 1 or v_cant > 999 or v_precio is null or v_precio < 0 then
      raise exception 'VETE:Revisá cantidades y precios';
    end if;
    if v_prod is not null then
      update public.productos
      set stock = case when stock is null then null else stock - v_cant end
      where id = v_prod and prestador_id = p_prestador and (stock is null or stock >= v_cant)
      returning nombre into v_nombre;
      if not found then
        select nombre into v_nombre from public.productos where id = v_prod and prestador_id = p_prestador;
        if v_nombre is null then
          raise exception 'VETE:Un producto no es de este negocio';
        end if;
        raise exception 'VETE:No hay stock suficiente de %', v_nombre;
      end if;
      if v_desc = '' then
        v_desc := v_nombre;
      end if;
    end if;
    if v_serv is not null then
      select nombre into v_nombre from public.servicios where id = v_serv and prestador_id = p_prestador;
      if not found then
        raise exception 'VETE:Un servicio no es de este negocio';
      end if;
      if v_desc = '' then
        v_desc := v_nombre;
      end if;
    end if;
    if v_desc = '' then
      raise exception 'VETE:Falta la descripción de un ítem';
    end if;
    insert into public.venta_items (venta_id, producto_id, servicio_id, descripcion, cantidad, precio_unitario, subtotal)
    values (v_venta, v_prod, v_serv, left(v_desc, 160), v_cant, v_precio, v_precio * v_cant);
    v_subtotal := v_subtotal + v_precio * v_cant;
  end loop;

  if coalesce(p_descuento, 0) < 0 or coalesce(p_descuento, 0) > v_subtotal then
    raise exception 'VETE:El descuento no puede superar el subtotal';
  end if;
  update public.ventas
  set subtotal = v_subtotal, descuento = coalesce(p_descuento, 0), total = v_subtotal - coalesce(p_descuento, 0)
  where id = v_venta;
  return v_venta;
end;
$$;

create or replace function public.cobrar_pedido(p_pedido uuid, p_usuario uuid, p_medio text)
returns uuid
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_ped public.pedidos;
  v_caja uuid;
  v_numero bigint;
  v_venta uuid;
  v_cliente text;
begin
  select id into v_venta from public.ventas where pedido_id = p_pedido;
  if found then
    return v_venta;
  end if;
  select * into v_ped from public.pedidos where id = p_pedido and estado = 'entregado';
  if not found then
    raise exception 'VETE:El pedido no está entregado';
  end if;
  select id into v_caja from public.caja_sesiones where prestador_id = v_ped.prestador_id and cerrada_en is null;
  select coalesce(nombre, email) into v_cliente from public.usuarios where id = v_ped.usuario_id;
  update public.prestadores set ultimo_comprobante = ultimo_comprobante + 1 where id = v_ped.prestador_id returning ultimo_comprobante into v_numero;

  insert into public.ventas (prestador_id, numero, caja_id, origen, pedido_id, cliente_nombre, cliente_usuario_id, subtotal, descuento, total, medio_pago, creado_por)
  values (
    v_ped.prestador_id, v_numero, v_caja, 'pedido', p_pedido, left(v_cliente, 120), v_ped.usuario_id,
    v_ped.subtotal + v_ped.envio_costo, v_ped.descuento_cupon + v_ped.descuento_puntos, v_ped.total, p_medio, p_usuario
  )
  returning id into v_venta;

  insert into public.venta_items (venta_id, producto_id, descripcion, cantidad, precio_unitario, subtotal)
  select v_venta, i.producto_id, left(i.nombre, 160), i.cantidad, i.precio_unitario, i.subtotal
  from public.pedido_items i where i.pedido_id = p_pedido;
  if v_ped.envio_costo > 0 then
    insert into public.venta_items (venta_id, descripcion, cantidad, precio_unitario, subtotal)
    values (v_venta, 'Envío', 1, v_ped.envio_costo, v_ped.envio_costo);
  end if;
  return v_venta;
end;
$$;

create or replace function public.anular_venta(p_venta uuid, p_usuario uuid, p_motivo text)
returns boolean
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_venta public.ventas;
begin
  update public.ventas
  set estado = 'anulada', motivo_anulacion = p_motivo, anulada_por = p_usuario, anulada_en = now()
  where id = p_venta and estado = 'emitida'
  returning * into v_venta;
  if not found then
    return false;
  end if;
  if v_venta.origen = 'mostrador' then
    update public.productos pr
    set stock = pr.stock + i.cantidad
    from public.venta_items i
    where i.venta_id = p_venta and pr.id = i.producto_id and pr.stock is not null;
  end if;
  return true;
end;
$$;

revoke execute on function public.registrar_venta(uuid, uuid, jsonb, numeric, text, text) from public, anon, authenticated;
grant execute on function public.registrar_venta(uuid, uuid, jsonb, numeric, text, text) to service_role;
revoke execute on function public.cobrar_pedido(uuid, uuid, text) from public, anon, authenticated;
grant execute on function public.cobrar_pedido(uuid, uuid, text) to service_role;
revoke execute on function public.anular_venta(uuid, uuid, text) from public, anon, authenticated;
grant execute on function public.anular_venta(uuid, uuid, text) to service_role;

select tablename, rowsecurity from pg_tables where schemaname = 'public' and tablename in ('caja_sesiones', 'ventas', 'venta_items', 'caja_movimientos');
