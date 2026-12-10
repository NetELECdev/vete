alter table public.mascota_tutores add column whatsapp_acepta boolean not null default false;
alter table public.mascota_tutores add column whatsapp_acepta_en timestamptz;

alter table public.notificaciones add column telefono text;
alter table public.notificaciones drop constraint notificaciones_check;
alter table public.notificaciones add constraint notificaciones_destino_check check (usuario_id is not null or email is not null or telefono is not null);

create index notificaciones_turno_idx on public.notificaciones ((datos ->> 'turno_id')) where estado = 'pendiente';

select conname from pg_constraint where conrelid = 'public.notificaciones'::regclass order by conname;
