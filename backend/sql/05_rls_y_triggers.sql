alter table public.usuarios enable row level security;
alter table public.prestadores enable row level security;
alter table public.prestador_miembros enable row level security;
alter table public.servicios enable row level security;
alter table public.mascotas enable row level security;
alter table public.mascota_tutores enable row level security;
alter table public.pacientes enable row level security;
alter table public.turnos enable row level security;
alter table public.atenciones enable row level security;
alter table public.condiciones enable row level security;
alter table public.recetas enable row level security;
alter table public.preventivos enable row level security;
alter table public.mediciones enable row level security;
alter table public.adjuntos enable row level security;
alter table public.notificaciones enable row level security;

create or replace function public.poner_actualizado_en()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  new.actualizado_en = now();
  return new;
end;
$$;

create trigger usuarios_actualizado_en before update on public.usuarios for each row execute function public.poner_actualizado_en();
create trigger prestadores_actualizado_en before update on public.prestadores for each row execute function public.poner_actualizado_en();
create trigger servicios_actualizado_en before update on public.servicios for each row execute function public.poner_actualizado_en();
create trigger mascotas_actualizado_en before update on public.mascotas for each row execute function public.poner_actualizado_en();
create trigger mascota_tutores_actualizado_en before update on public.mascota_tutores for each row execute function public.poner_actualizado_en();
create trigger turnos_actualizado_en before update on public.turnos for each row execute function public.poner_actualizado_en();
create trigger atenciones_actualizado_en before update on public.atenciones for each row execute function public.poner_actualizado_en();

create or replace function public.crear_usuario_desde_auth()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
begin
  insert into public.usuarios (id, email, nombre)
  values (
    new.id,
    new.email,
    coalesce(new.raw_user_meta_data ->> 'full_name', new.raw_user_meta_data ->> 'name', split_part(new.email, '@', 1))
  )
  on conflict (id) do nothing;
  return new;
end;
$$;

revoke execute on function public.crear_usuario_desde_auth() from public, anon, authenticated;

create trigger al_crear_usuario_auth after insert on auth.users for each row execute function public.crear_usuario_desde_auth();
