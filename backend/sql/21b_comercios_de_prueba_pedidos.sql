update public.prestadores
set pedidos_online = true,
    retiro_en_local = true,
    envio_a_domicilio = true,
    envio_costo = 2500,
    envio_gratis_desde = 60000,
    envio_zona = 'Solo dentro de General Alvear (zona ficticia de prueba)'
where es_prueba;

select nombre, pedidos_online, retiro_en_local, envio_a_domicilio, envio_costo, envio_gratis_desde from public.prestadores where es_prueba;
