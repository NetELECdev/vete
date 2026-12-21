// Módulos del panel de cada negocio. Los fijos y opcionales por tipo los decide el backend (backend/app/modulos.py).

export type Modulo =
  | 'agenda'
  | 'pacientes'
  | 'recetas'
  | 'estadias'
  | 'servicios'
  | 'productos'
  | 'caja'
  | 'adopciones'
  | 'campanas'
  | 'contenidos'
  | 'resenas'
  | 'equipo'
  | 'datos'

export const INFO_MODULO: Record<Modulo, { titulo: string; texto: string; icono: string }> = {
  agenda: { titulo: 'Agenda de turnos', texto: 'Turnos online y del mostrador, con recordatorios.', icono: 'calendar-event' },
  pacientes: { titulo: 'Pacientes e historia clínica', texto: 'Fichas de las mascotas que atendés.', icono: 'clipboard-heart' },
  recetas: { titulo: 'Recetas', texto: 'Recetas y pedidos de reposición.', icono: 'pill' },
  estadias: { titulo: 'Estadías', texto: 'Reservas de alojamiento por noche o por día.', icono: 'bed' },
  servicios: { titulo: 'Servicios y precios', texto: 'Lo que ofrecés, con duración y precio.', icono: 'tag' },
  productos: { titulo: 'Productos y pedidos', texto: 'Catálogo, pedidos online, cupones y puntos.', icono: 'shopping-cart' },
  caja: { titulo: 'Caja', texto: 'Ventas del mostrador y cierre de caja.', icono: 'coin' },
  adopciones: { titulo: 'Adopciones', texto: 'Publicar mascotas en adopción y recibir solicitudes.', icono: 'home-heart' },
  campanas: { titulo: 'Campañas', texto: 'Pedir donaciones, insumos o voluntarios.', icono: 'heart-handshake' },
  contenidos: { titulo: 'Contenidos', texto: 'Consejos y programas que se ven en Aprender.', icono: 'book' },
  resenas: { titulo: 'Reseñas', texto: 'Opiniones de quienes te eligieron.', icono: 'star' },
  equipo: { titulo: 'Equipo', texto: 'Invitar profesionales y recepción.', icono: 'users' },
  datos: { titulo: 'Datos', texto: 'Ficha, horarios y zona.', icono: 'settings' },
}
