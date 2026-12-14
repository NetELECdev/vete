# Comercios de prueba

Para probar la fase 4 hay 2 comercios FICTICIOS (no son negocios reales):

- Pet Shop Demo Uno (prueba)
- Alimentos Demo Dos (prueba)

Están marcados con `prestadores.es_prueba = true`. En la ficha pública muestran el cartel
"Comercio de prueba" y en el comparador de alimentos una etiqueta. Las marcas de los
productos también son inventadas ("Marca Demo A", "Marca Demo B"...).

Crear: correr `backend/sql/20_comercios_de_prueba.sql` (se puede correr más de una vez).
El titular es el primer usuario con rol admin.

Borrar todo antes del lanzamiento: `backend/sql/20b_borrar_comercios_de_prueba.sql`
(borra los comercios con es_prueba y, en cascada, sus productos y membresías).

## Pedidos (paso 21)

`backend/sql/21b_comercios_de_prueba_pedidos.sql` prende los pedidos online en los 2 comercios
de prueba: retiro en el local y envío ficticio de $2.500, gratis desde $60.000.
Los pedidos no cobran nada: el cliente paga al comercio al retirar o recibir.

## Cupones y puntos (paso 22)

`backend/sql/22b_comercios_de_prueba_promos.sql` prende los puntos en los 2 comercios de prueba
(10 puntos cada $1.000, cada punto vale $2, canje desde 50) y crea 2 cupones de prueba,
visibles en la ficha: PRUEBA10 (10%, Pet Shop Demo Uno) y PRUEBA5000 ($5.000 desde $40.000,
Alimentos Demo Dos). Vencen a los 30 días de correr el SQL.

## Cuidador de prueba (paso 24)

`backend/sql/24b_cuidador_de_prueba.sql` crea "Cuidados Demo Tres (prueba)", guardería ficticia
en General Alvear (perros y gatos, a domicilio hasta 5 km) con Alojamiento ($15.000 la noche,
3 lugares), Guardería de día ($9.000 el día, 5 lugares) y Paseo de 1 hora (turno).
El 20b_borrar también lo borra porque está marcado con es_prueba.

## Refugio de prueba (paso 27)

`backend/sql/27b_refugio_de_prueba.sql` crea "Refugio Demo Cuatro (prueba)", ficticio, con tres animales inventados (Lucero, Mora y Tango, todos con "(prueba)" en el nombre). Se borra junto con los demás con `20b_borrar_comercios_de_prueba.sql`, porque también está marcado como `es_prueba`.

## Contenidos de prueba (paso 30)

`backend/sql/30b_contenidos_de_prueba.sql` crea un consejo, una noticia y un programa de 4 lecciones firmados por Vete, marcados con `es_prueba`. Antes del lanzamiento, borralos con `30c_borrar_contenidos_de_prueba.sql`, o hacé que un veterinario o adiestrador los revise y reescriba. Los contenidos de los negocios de prueba se borran solos al borrar esos negocios.

## Avisos de perdidas y encontradas de prueba (paso 33)

`backend/sql/33b_perdidas_de_prueba.sql` crea dos avisos ficticios en General Alvear (un perro perdido, "Firulete (prueba)", y una gata encontrada), publicados por la cuenta admin, sin teléfono y marcados con `es_prueba`. Antes del lanzamiento, borralos con `33c_borrar_perdidas_de_prueba.sql`.

## Lugares pet friendly de prueba (paso 35)

`backend/sql/35b_lugares_de_prueba.sql` crea tres lugares ficticios en General Alvear (un café, una plaza y una hostería), ya publicados y marcados con `es_prueba`. Antes del lanzamiento, borralos con `35c_borrar_lugares_de_prueba.sql`.
