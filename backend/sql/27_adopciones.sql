create table public.adopciones (
  id uuid primary key default gen_random_uuid(),
  prestador_id uuid not null references public.prestadores (id) on delete cascade,
  nombre text not null check (char_length(nombre) between 1 and 60),
  especie text not null check (especie in ('perro', 'gato', 'ave', 'conejo', 'roedor', 'reptil', 'otro')),
  sexo text not null default 'desconocido' check (sexo in ('macho', 'hembra', 'desconocido')),
  tamano text check (tamano in ('chico', 'mediano', 'grande')),
  fecha_nacimiento date,
  castrada boolean not null default false,
  vacunada boolean not null default false,
  desparasitada boolean not null default false,
  descripcion text check (descripcion is null or char_length(descripcion) <= 2000),
  requisitos text check (requisitos is null or char_length(requisitos) <= 1000),
  fotos text[] not null default '{}' check (cardinality(fotos) <= 6),
  estado text not null default 'disponible' check (estado in ('disponible', 'reservada', 'adoptada', 'pausada')),
  mascota_id uuid references public.mascotas (id) on delete set null,
  adoptado_por uuid references public.usuarios (id) on delete set null,
  adoptada_en timestamptz,
  creado_por uuid references public.usuarios (id) on delete set null,
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now()
);

create index adopciones_estado_idx on public.adopciones (estado, creado_en desc);
create index adopciones_prestador_idx on public.adopciones (prestador_id, estado);

create table public.adopcion_solicitudes (
  id uuid primary key default gen_random_uuid(),
  adopcion_id uuid not null references public.adopciones (id) on delete cascade,
  usuario_id uuid not null references public.usuarios (id) on delete cascade,
  mensaje text not null check (char_length(mensaje) between 10 and 2000),
  vivienda text not null check (vivienda in ('casa', 'departamento', 'campo', 'otro')),
  patio boolean not null default false,
  chicos boolean not null default false,
  otras_mascotas text check (otras_mascotas is null or char_length(otras_mascotas) <= 300),
  telefono text check (telefono is null or char_length(telefono) <= 30),
  estado text not null default 'enviada' check (estado in ('enviada', 'en_charla', 'aprobada', 'rechazada', 'cancelada')),
  respuesta text check (respuesta is null or char_length(respuesta) <= 500),
  creado_en timestamptz not null default now(),
  actualizado_en timestamptz not null default now()
);

create unique index adopcion_solicitudes_activa_uq on public.adopcion_solicitudes (adopcion_id, usuario_id)
  where estado in ('enviada', 'en_charla', 'aprobada');
create index adopcion_solicitudes_usuario_idx on public.adopcion_solicitudes (usuario_id, creado_en desc);
create index adopcion_solicitudes_adopcion_idx on public.adopcion_solicitudes (adopcion_id, estado);

alter table public.adopciones enable row level security;
alter table public.adopcion_solicitudes enable row level security;

create trigger adopciones_actualizado_en before update on public.adopciones for each row execute function public.poner_actualizado_en();
create trigger adopcion_solicitudes_actualizado_en before update on public.adopcion_solicitudes for each row execute function public.poner_actualizado_en();

create or replace function public.entregar_adopcion(p_adopcion uuid, p_solicitud uuid)
returns uuid
language plpgsql
security definer
set search_path = public
as $$
declare
  v_adop public.adopciones;
  v_sol public.adopcion_solicitudes;
  v_mascota uuid;
begin
  select * into v_adop from public.adopciones where id = p_adopcion for update;
  if not found then
    raise exception 'VETE:No encontramos esa publicación';
  end if;
  if v_adop.estado = 'adoptada' then
    raise exception 'VETE:Ya figura como adoptada';
  end if;
  select * into v_sol from public.adopcion_solicitudes where id = p_solicitud and adopcion_id = p_adopcion for update;
  if not found then
    raise exception 'VETE:No encontramos esa solicitud';
  end if;
  if v_sol.estado not in ('en_charla', 'aprobada') then
    raise exception 'VETE:Primero aprobá la solicitud';
  end if;

  insert into public.mascotas (nombre, especie, sexo, fecha_nacimiento, nacimiento_aproximado, castrada, senas, creado_por)
  values (v_adop.nombre, v_adop.especie, v_adop.sexo, v_adop.fecha_nacimiento, v_adop.fecha_nacimiento is not null,
          v_adop.castrada, left(v_adop.descripcion, 500), v_sol.usuario_id)
  returning id into v_mascota;

  insert into public.mascota_tutores (mascota_id, usuario_id, rol, estado)
  values (v_mascota, v_sol.usuario_id, 'titular', 'activo');

  update public.adopciones
     set estado = 'adoptada', mascota_id = v_mascota, adoptado_por = v_sol.usuario_id, adoptada_en = now()
   where id = p_adopcion;

  update public.adopcion_solicitudes set estado = 'aprobada' where id = p_solicitud;
  update public.adopcion_solicitudes
     set estado = 'rechazada', respuesta = coalesce(respuesta, 'Ya encontró familia')
   where adopcion_id = p_adopcion and id <> p_solicitud and estado in ('enviada', 'en_charla', 'aprobada');

  return v_mascota;
end;
$$;

revoke execute on function public.entregar_adopcion(uuid, uuid) from public, anon, authenticated;
grant execute on function public.entregar_adopcion(uuid, uuid) to service_role;

select tablename, rowsecurity from pg_tables where schemaname = 'public' and tablename in ('adopciones', 'adopcion_solicitudes');
