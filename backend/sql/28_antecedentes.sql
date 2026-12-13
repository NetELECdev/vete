create table public.tutor_calificaciones (
  id uuid primary key default gen_random_uuid(),
  prestador_id uuid not null references public.prestadores (id) on delete cascade,
  usuario_id uuid not null references public.usuarios (id) on delete cascade,
  turno_id uuid unique references public.turnos (id) on delete cascade,
  estadia_id uuid unique references public.estadias (id) on delete cascade,
  puntaje integer not null check (puntaje between 1 and 5),
  comentario text check (comentario is null or char_length(comentario) <= 300),
  calificado_por uuid references public.usuarios (id) on delete set null,
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now(),
  check (num_nonnulls(turno_id, estadia_id) = 1)
);

create index tutor_calificaciones_usuario_idx on public.tutor_calificaciones (usuario_id, creado_en desc);

alter table public.tutor_calificaciones enable row level security;

create trigger tutor_calificaciones_actualizado_en before update on public.tutor_calificaciones for each row execute function public.poner_actualizado_en();

alter table public.adopcion_solicitudes add column comparte_antecedentes boolean not null default false;

create or replace function public.antecedentes_tutor(p_usuario uuid)
returns jsonb
language sql
stable
security definer
set search_path = public
as $$
  with mias as (
    select m.id
    from public.mascota_tutores t
    join public.mascotas m on m.id = t.mascota_id
    where t.usuario_id = p_usuario and t.estado = 'activo' and t.rol = 'titular'
  ),
  vivas as (
    select m.id from public.mascotas m join mias on mias.id = m.id where m.fallecida_en is null
  ),
  ultimos as (
    select distinct on (p.mascota_id, p.tipo) p.mascota_id, p.proxima_en
    from public.preventivos p join vivas v on v.id = p.mascota_id
    order by p.mascota_id, p.tipo, p.aplicada_en desc
  ),
  por_mascota as (
    select v.id,
           count(u.mascota_id) as registros,
           count(u.mascota_id) filter (where u.proxima_en < current_date) as vencidos
    from vivas v left join ultimos u on u.mascota_id = v.id
    group by v.id
  ),
  turnos_mios as (
    select t.estado from public.turnos t join mias on mias.id = t.mascota_id
    where t.inicio > now() - interval '2 years' and t.inicio < now()
  ),
  califs as (
    select c.puntaje, c.comentario, c.creado_en, p.nombre as negocio, p.tipo
    from public.tutor_calificaciones c join public.prestadores p on p.id = c.prestador_id
    where c.usuario_id = p_usuario
  )
  select jsonb_build_object(
    'miembro_desde', (select creado_en from public.usuarios where id = p_usuario),
    'mascotas', (select count(*) from vivas),
    'mascotas_al_dia', (select count(*) from por_mascota where registros > 0 and vencidos = 0),
    'mascotas_con_vencidos', (select count(*) from por_mascota where vencidos > 0),
    'mascotas_sin_registros', (select count(*) from por_mascota where registros = 0),
    'turnos_atendidos', (select count(*) from turnos_mios where estado = 'atendido'),
    'turnos_ausentes', (select count(*) from turnos_mios where estado = 'ausente'),
    'estadias_finalizadas', (select count(*) from public.estadias where usuario_id = p_usuario and estado = 'finalizada'),
    'estadias_canceladas', (select count(*) from public.estadias where usuario_id = p_usuario and estado = 'cancelada' and cancelada_por = 'tutor'),
    'adopciones_previas', (select count(*) from public.adopciones where adoptado_por = p_usuario),
    'calificaciones', (select count(*) from califs),
    'promedio', (select round(avg(puntaje)::numeric, 1) from califs),
    'comentarios', coalesce((
      select jsonb_agg(jsonb_build_object('puntaje', puntaje, 'comentario', comentario, 'negocio', negocio, 'tipo', tipo, 'fecha', creado_en::date) order by creado_en desc)
      from (select * from califs where comentario is not null order by creado_en desc limit 5) x
    ), '[]'::jsonb)
  );
$$;

revoke execute on function public.antecedentes_tutor(uuid) from public, anon, authenticated;
grant execute on function public.antecedentes_tutor(uuid) to service_role;

select tablename, rowsecurity from pg_tables where schemaname = 'public' and tablename = 'tutor_calificaciones';
