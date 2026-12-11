alter table public.usuarios add column calendario_token text;
create unique index usuarios_calendario_token_idx on public.usuarios (calendario_token) where calendario_token is not null;

alter table public.mascotas add column peso_min numeric(6, 2) check (peso_min is null or peso_min > 0);
alter table public.mascotas add column peso_max numeric(6, 2) check (peso_max is null or peso_max > 0);
alter table public.mascotas add constraint mascotas_rango_peso_check check (peso_min is null or peso_max is null or peso_max > peso_min);

select column_name from information_schema.columns where table_schema = 'public' and ((table_name = 'usuarios' and column_name = 'calendario_token') or (table_name = 'mascotas' and column_name in ('peso_min', 'peso_max')));
