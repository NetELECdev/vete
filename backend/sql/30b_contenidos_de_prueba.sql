insert into public.contenidos (tipo, tema, especies, titulo, resumen, cuerpo, estado, es_prueba, publicado_en, autor_id)
select v.tipo, v.tema, v.especies, v.titulo, v.resumen, v.cuerpo, 'publicado', true, now(), u.id
from (values
  ('consejo', 'cuidados', array['perro', 'gato'], 'Golpe de calor: cómo prevenirlo (prueba)',
   'Texto de prueba. Antes de publicarlo de verdad, que lo revise un veterinario.',
   E'Este texto es de prueba y lo tiene que revisar un veterinario antes de publicarse.\n\nEn días de calor, dejá siempre agua fresca y sombra. Evitá los paseos en las horas de más sol y no dejes a tu mascota dentro de un auto.\n\nSi la ves jadeando mucho, decaída o con las encías muy rojas, llevala a la sombra, mojale las patas y consultá a tu veterinaria.'),
  ('noticia', 'adopcion', array[]::text[], 'Vete suma adopciones y campañas (prueba)',
   'Noticia de prueba para ver cómo se muestran las novedades.',
   E'Noticia de prueba.\n\nLos refugios ya pueden publicar mascotas en adopción y campañas solidarias desde su panel.')
) as v(tipo, tema, especies, titulo, resumen, cuerpo)
cross join (select id from public.usuarios where rol = 'admin' order by creado_en limit 1) u
where not exists (select 1 from public.contenidos c where c.titulo = v.titulo);

insert into public.contenidos (tipo, tema, especies, titulo, resumen, cuerpo, estado, es_prueba, publicado_en, autor_id)
select 'programa', 'adiestramiento', array['perro'], 'Que venga cuando lo llamás (prueba)',
  'Programa de prueba en 4 lecciones. Lo tiene que revisar un adiestrador antes de publicarse.',
  E'Programa de prueba.\n\nPracticá pocos minutos por día, siempre con premios y sin retos.', 'publicado', true, now(), u.id
from (select id from public.usuarios where rol = 'admin' order by creado_en limit 1) u
where not exists (select 1 from public.contenidos c where c.titulo = 'Que venga cuando lo llamás (prueba)');

insert into public.programa_lecciones (contenido_id, orden, titulo, cuerpo, minutos)
select c.id, v.orden, v.titulo, v.cuerpo, v.minutos
from (values
  (1, 'Elegí la palabra y el premio', 'Usá siempre la misma palabra, por ejemplo "¡Vení!". Tené a mano premios chiquitos que le encanten.', 5),
  (2, 'Adentro y sin distracciones', 'A dos metros, decí la palabra una sola vez. Cuando llegue, premio y fiesta. Repetí 5 veces.', 5),
  (3, 'Sumá distancia', 'Probá desde otra habitación. Si no viene, acercate y volvé a empezar más cerca.', 10),
  (4, 'Afuera con correa larga', 'En una plaza tranquila, con correa larga, practicá lo mismo. Nunca lo llames para retarlo.', 15)
) as v(orden, titulo, cuerpo, minutos)
join public.contenidos c on c.titulo = 'Que venga cuando lo llamás (prueba)'
where not exists (select 1 from public.programa_lecciones l where l.contenido_id = c.id and l.orden = v.orden);

select c.tipo, c.titulo, c.estado, (select count(*) from public.programa_lecciones l where l.contenido_id = c.id) as lecciones
from public.contenidos c where c.es_prueba order by c.tipo;
