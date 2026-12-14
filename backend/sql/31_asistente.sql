create table public.asistente_uso (
  usuario_id uuid not null references public.usuarios (id) on delete cascade,
  dia date not null,
  mensajes integer not null default 0,
  tokens_entrada integer not null default 0,
  tokens_salida integer not null default 0,
  primary key (usuario_id, dia)
);

alter table public.asistente_uso enable row level security;

create or replace function public.reservar_mensaje_asistente(p_usuario uuid, p_dia date, p_limite integer)
returns integer
language plpgsql
security definer
set search_path = public
as $$
declare
  v_usados integer;
begin
  insert into public.asistente_uso (usuario_id, dia, mensajes)
  values (p_usuario, p_dia, 1)
  on conflict (usuario_id, dia) do update
    set mensajes = public.asistente_uso.mensajes + 1
    where public.asistente_uso.mensajes < p_limite
  returning mensajes into v_usados;
  return v_usados;
end;
$$;

create or replace function public.sumar_tokens_asistente(p_usuario uuid, p_dia date, p_entrada integer, p_salida integer)
returns void
language sql
security definer
set search_path = public
as $$
  update public.asistente_uso
     set tokens_entrada = tokens_entrada + p_entrada, tokens_salida = tokens_salida + p_salida
   where usuario_id = p_usuario and dia = p_dia;
$$;

revoke execute on function public.reservar_mensaje_asistente(uuid, date, integer) from public, anon, authenticated;
grant execute on function public.reservar_mensaje_asistente(uuid, date, integer) to service_role;
revoke execute on function public.sumar_tokens_asistente(uuid, date, integer, integer) from public, anon, authenticated;
grant execute on function public.sumar_tokens_asistente(uuid, date, integer, integer) to service_role;

select tablename, rowsecurity from pg_tables where schemaname = 'public' and tablename = 'asistente_uso';
