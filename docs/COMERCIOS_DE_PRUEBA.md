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
