select id, nombre from public.prestadores where es_prueba;

delete from public.prestadores where es_prueba;

select count(*) as quedan_de_prueba from public.prestadores where es_prueba;
