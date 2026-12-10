select tablename, rowsecurity from pg_tables where schemaname = 'public' order by tablename;
select count(*) as tablas_sin_rls from pg_tables where schemaname = 'public' and not rowsecurity;
select trigger_name, event_object_schema, event_object_table from information_schema.triggers where trigger_name = 'al_crear_usuario_auth';
