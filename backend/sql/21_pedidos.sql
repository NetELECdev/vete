alter table public.prestadores add column if not exists pedidos_online boolean not null default false;
alter table public.prestadores add column if not exists retiro_en_local boolean not null default true;
alter table public.prestadores add column if not exists envio_a_domicilio boolean not null default false;
alter table public.prestadores add column if not exists envio_costo numeric(12, 2) not null default 0 check (envio_costo >= 0);
alter table public.prestadores add column if not exists envio_gratis_desde numeric(12, 2) check (envio_gratis_desde is null or envio_gratis_desde > 0);
alter table public.prestadores add column if not exists envio_zona text check (envio_zona is null or char_length(envio_zona) <= 200);
alter table public.prestadores add column if not exists pedido_minimo numeric(12, 2) not null default 0 check (pedido_minimo >= 0);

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
  p.pedido_minimo
from public.prestadores p;

create table public.pedidos (
  id uuid primary key default gen_random_uuid(),
  numero bigint generated always as identity,
  prestador_id uuid not null references public.prestadores (id) on delete cascade,
  usuario_id uuid references public.usuarios (id) on delete set null,
  estado text not null default 'nuevo' check (estado in ('nuevo', 'confirmado', 'listo', 'enviado', 'entregado', 'cancelado')),
  entrega text not null check (entrega in ('retiro', 'envio')),
  direccion text check (direccion is null or char_length(direccion) <= 200),
  telefono text check (telefono is null or char_length(telefono) <= 30),
  nota text check (nota is null or char_length(nota) <= 500),
  subtotal numeric(12, 2) not null default 0,
  envio_costo numeric(12, 2) not null default 0,
  total numeric(12, 2) not null default 0,
  cancelado_por text check (cancelado_por is null or cancelado_por in ('cliente', 'negocio')),
  motivo_cancelacion text check (motivo_cancelacion is null or char_length(motivo_cancelacion) <= 300),
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now()
);

create table public.pedido_items (
  id uuid primary key default gen_random_uuid(),
  pedido_id uuid not null references public.pedidos (id) on delete cascade,
  producto_id uuid references public.productos (id) on delete set null,
  nombre text not null,
  marca text,
  precio_unitario numeric(12, 2) not null,
  cantidad integer not null check (cantidad between 1 and 99),
  subtotal numeric(12, 2) not null
);

create index pedidos_prestador_idx on public.pedidos (prestador_id, estado, creado_en desc);
create index pedidos_usuario_idx on public.pedidos (usuario_id, creado_en desc);
create index pedido_items_pedido_idx on public.pedido_items (pedido_id);

alter table public.pedidos enable row level security;
alter table public.pedido_items enable row level security;

create trigger pedidos_actualizado_en before update on public.pedidos for each row execute function public.poner_actualizado_en();

create or replace function public.crear_pedido(
  p_usuario uuid,
  p_prestador uuid,
  p_items jsonb,
  p_entrega text,
  p_direccion text,
  p_telefono text,
  p_nota text,
  p_total_esperado numeric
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
  v_nombre text;
  v_pedido uuid;
  v_precio numeric;
  v_subtotal numeric := 0;
  v_envio numeric := 0;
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
  if p_total_esperado is not null and abs(p_total_esperado - (v_subtotal + v_envio)) > 0.5 then
    raise exception 'VETE:Cambiaron los precios. Revisá el carrito: el total ahora es $%', round(v_subtotal + v_envio);
  end if;

  update public.pedidos set subtotal = v_subtotal, envio_costo = v_envio, total = v_subtotal + v_envio where id = v_pedido;
  return v_pedido;
end;
$$;

create or replace function public.cancelar_pedido(p_pedido uuid, p_por text, p_motivo text)
returns boolean
language plpgsql
security invoker
set search_path = ''
as $$
begin
  update public.pedidos
  set estado = 'cancelado', cancelado_por = p_por, motivo_cancelacion = p_motivo
  where id = p_pedido and estado in ('nuevo', 'confirmado', 'listo');
  if not found then
    return false;
  end if;
  update public.productos pr
  set stock = pr.stock + i.cantidad
  from public.pedido_items i
  where i.pedido_id = p_pedido and pr.id = i.producto_id and pr.stock is not null;
  return true;
end;
$$;

revoke execute on function public.crear_pedido(uuid, uuid, jsonb, text, text, text, text, numeric) from public, anon, authenticated;
grant execute on function public.crear_pedido(uuid, uuid, jsonb, text, text, text, text, numeric) to service_role;
revoke execute on function public.cancelar_pedido(uuid, text, text) from public, anon, authenticated;
grant execute on function public.cancelar_pedido(uuid, text, text) to service_role;

select tablename, rowsecurity from pg_tables where schemaname = 'public' and tablename in ('pedidos', 'pedido_items');
