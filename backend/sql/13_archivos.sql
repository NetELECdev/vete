insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('vete-archivos', 'vete-archivos', false, 10485760, array['image/jpeg', 'image/png', 'image/webp', 'application/pdf'])
on conflict (id) do update set public = false, file_size_limit = excluded.file_size_limit, allowed_mime_types = excluded.allowed_mime_types;

create index if not exists adjuntos_mascota_idx on public.adjuntos (mascota_id, creado_en desc);

select id, public, file_size_limit, allowed_mime_types from storage.buckets where id = 'vete-archivos';
