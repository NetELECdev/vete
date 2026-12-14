select id, tipo, titulo from public.contenidos where es_prueba;

delete from public.contenidos where es_prueba;

select count(*) as quedan_de_prueba from public.contenidos where es_prueba;
