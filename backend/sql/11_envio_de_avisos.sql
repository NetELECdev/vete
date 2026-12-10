alter table public.notificaciones drop constraint notificaciones_estado_check;
alter table public.notificaciones add constraint notificaciones_estado_check check (estado in ('pendiente', 'enviando', 'enviada', 'error', 'cancelada'));
alter table public.notificaciones add column reclamada_en timestamptz;
alter table public.notificaciones add column proveedor_id text;

create or replace function public.reclamar_notificaciones(p_canales text[], p_limite integer default 50)
returns setof public.notificaciones
language sql
volatile
security invoker
set search_path = ''
as $$
  update public.notificaciones n
  set estado = 'enviando', reclamada_en = now()
  where n.id in (
    select x.id
    from public.notificaciones x
    where x.canal = any (p_canales)
      and (
        (x.estado = 'pendiente' and x.programada_para <= now())
        or (x.estado = 'enviando' and x.reclamada_en < now() - interval '15 minutes')
      )
    order by x.programada_para
    limit least(greatest(coalesce(p_limite, 50), 1), 100)
    for update skip locked
  )
  returning n.*;
$$;

revoke execute on function public.reclamar_notificaciones(text[], integer) from public, anon, authenticated;
grant execute on function public.reclamar_notificaciones(text[], integer) to service_role;

select estado, canal, count(*) from public.notificaciones group by estado, canal order by estado, canal;
