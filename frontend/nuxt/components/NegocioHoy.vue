<script setup lang="ts">
interface Turno {
  id: string
  inicio: string
  estado: 'pedido' | 'confirmado' | 'atendido' | 'ausente' | 'cancelado'
  mascota: { nombre: string; especie: string } | null
  servicio: { nombre: string } | null
  profesional: { nombre: string | null } | null
}
interface Hoy {
  fecha: string
  modulos: string[]
  turnos?: Turno[]
  turnos_por_confirmar?: number
  estadias?: { pedidas: number; entran: number; salen: number; alojadas: number }
  pedidos?: { nuevos: number; en_curso: number }
  reposiciones?: number
  solicitudes_adopcion?: number
  aportes_por_confirmar?: number
  resenas_sin_responder?: number
  mensajes_sin_leer?: number
  tutores_para_calificar?: number
}
interface Pendiente {
  clave: string
  cantidad: number
  texto: [string, string]
  icono: string
  ir: string
}

const props = defineProps<{ prestadorId: string; nombre: string }>()
const emit = defineEmits<{ ir: [pestania: string] }>()
const api = useApi()
const datos = ref<Hoy | null>(null)
const error = ref('')

const ZONA = 'America/Argentina/Buenos_Aires'
const fechaLarga = computed(() => {
  if (!datos.value) return ''
  const t = new Date(`${datos.value.fecha}T12:00:00-03:00`).toLocaleDateString('es-AR', { weekday: 'long', day: 'numeric', month: 'long', timeZone: ZONA })
  return t.charAt(0).toUpperCase() + t.slice(1)
})
const hora = (iso: string) => new Date(iso).toLocaleTimeString('es-AR', { hour: '2-digit', minute: '2-digit', hourCycle: 'h23', timeZone: ZONA })
const plural = (n: number, uno: string, varios: string) => `${n} ${n === 1 ? uno : varios}`

const pendientes = computed<Pendiente[]>(() => {
  const d = datos.value
  if (!d) return []
  const conEstadias = d.modulos.includes('estadias')
  const lista: Pendiente[] = [
    { clave: 'turnos', cantidad: d.turnos_por_confirmar ?? 0, texto: ['turno para confirmar', 'turnos para confirmar'], icono: 'calendar-event', ir: 'agenda' },
    { clave: 'estadias', cantidad: d.estadias?.pedidas ?? 0, texto: ['reserva de estadía para responder', 'reservas de estadía para responder'], icono: 'bed', ir: 'estadias' },
    { clave: 'pedidos', cantidad: d.pedidos?.nuevos ?? 0, texto: ['pedido nuevo', 'pedidos nuevos'], icono: 'shopping-bag', ir: 'pedidos' },
    { clave: 'reposiciones', cantidad: d.reposiciones ?? 0, texto: ['pedido de reposición de receta', 'pedidos de reposición de recetas'], icono: 'pill', ir: 'recetas' },
    { clave: 'adopciones', cantidad: d.solicitudes_adopcion ?? 0, texto: ['solicitud de adopción nueva', 'solicitudes de adopción nuevas'], icono: 'heart-handshake', ir: 'adopciones' },
    { clave: 'aportes', cantidad: d.aportes_por_confirmar ?? 0, texto: ['aporte a campaña para confirmar', 'aportes a campañas para confirmar'], icono: 'coin', ir: 'campanas' },
    { clave: 'mensajes', cantidad: d.mensajes_sin_leer ?? 0, texto: ['mensaje sin leer', 'mensajes sin leer'], icono: 'message-circle', ir: conEstadias ? 'estadias' : 'agenda' },
    { clave: 'calificar', cantidad: d.tutores_para_calificar ?? 0, texto: ['tutor para calificar', 'tutores para calificar'], icono: 'users', ir: d.modulos.includes('agenda') ? 'agenda' : 'estadias' },
    { clave: 'resenas', cantidad: d.resenas_sin_responder ?? 0, texto: ['reseña sin responder', 'reseñas sin responder'], icono: 'star', ir: 'resenas' },
  ]
  return lista.filter((p) => p.cantidad > 0)
})

const ESTADO_TURNO: Record<string, string> = { pedido: 'Por confirmar', confirmado: 'Confirmado', atendido: 'Atendido', ausente: 'Ausente' }

async function cargar() {
  error.value = ''
  try {
    datos.value = await api.get<Hoy>(`/prestadores/${props.prestadorId}/hoy`)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar el resumen'
  }
}
onMounted(cargar)
defineExpose({ cargar })
</script>

<template>
  <section class="hoy">
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-else-if="!datos" class="mensaje">Cargando el día…</p>
    <template v-else>
      <div class="encabezado">
        <h2>{{ fechaLarga }}</h2>
        <button class="boton secundario chico" type="button" @click="cargar">Actualizar</button>
      </div>

      <h3>Para atender</h3>
      <ul v-if="pendientes.length" class="pendientes">
        <li v-for="p in pendientes" :key="p.clave">
          <button type="button" class="tarjeta pendiente" @click="emit('ir', p.ir)">
            <span class="icono"><Icono :nombre="p.icono" tam="22" /></span>
            <span class="numero">{{ p.cantidad }}</span>
            <span class="texto">{{ p.cantidad === 1 ? p.texto[0] : p.texto[1] }}</span>
          </button>
        </li>
      </ul>
      <p v-else class="tarjeta al-dia"><Icono nombre="circle-check" tam="22" /> Todo al día: no hay nada pendiente.</p>

      <template v-if="datos.estadias">
        <h3>Estadías de hoy</h3>
        <div class="tarjeta cifras">
          <button type="button" @click="emit('ir', 'estadias')"><strong>{{ datos.estadias.entran }}</strong> entran</button>
          <button type="button" @click="emit('ir', 'estadias')"><strong>{{ datos.estadias.salen }}</strong> salen</button>
          <button type="button" @click="emit('ir', 'estadias')"><strong>{{ datos.estadias.alojadas }}</strong> alojadas</button>
        </div>
      </template>

      <template v-if="datos.pedidos && datos.pedidos.en_curso">
        <h3>Pedidos</h3>
        <button type="button" class="tarjeta fila-link" @click="emit('ir', 'pedidos')">
          <Icono nombre="package" tam="20" /> {{ plural(datos.pedidos.en_curso, 'pedido en curso', 'pedidos en curso') }} (confirmados, listos o enviados)
        </button>
      </template>

      <template v-if="datos.turnos">
        <h3>Turnos de hoy</h3>
        <p v-if="!datos.turnos.length" class="tarjeta vacio">No hay turnos para hoy.</p>
        <ul v-else class="tarjeta turnos">
          <li v-for="t in datos.turnos" :key="t.id" :class="{ hecho: t.estado === 'atendido' || t.estado === 'ausente' }">
            <span class="hora">{{ hora(t.inicio) }}</span>
            <span class="quien">
              <strong>{{ t.mascota?.nombre ?? 'Mascota' }}</strong>
              <small>{{ t.servicio?.nombre ?? 'Turno' }}<template v-if="t.profesional?.nombre"> · {{ t.profesional.nombre }}</template></small>
            </span>
            <span class="etiqueta" :data-estado="t.estado === 'pedido' ? 'pendiente' : t.estado === 'confirmado' ? 'aprobado' : undefined">{{ ESTADO_TURNO[t.estado] }}</span>
          </li>
        </ul>
        <button v-if="datos.turnos.length" class="boton secundario" type="button" @click="emit('ir', 'agenda')">Ir a la agenda</button>
      </template>
    </template>
  </section>
</template>

<style scoped>
.hoy {
  display: grid;
  gap: 0.75rem;
}
.encabezado {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.5rem;
}
.encabezado h2 {
  margin: 0;
  font-size: 1.3rem;
}
h3 {
  margin: 0.5rem 0 0;
}
.chico {
  padding: 0.35rem 0.8rem;
  font-size: 0.9rem;
}
.pendientes {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
  gap: 0.6rem;
}
.pendiente {
  width: 100%;
  height: 100%;
  display: grid;
  grid-template-columns: auto 1fr;
  align-items: center;
  gap: 0.25rem 0.6rem;
  text-align: left;
  font: inherit;
  color: var(--texto);
  cursor: pointer;
}
.pendiente .icono {
  grid-row: span 2;
  display: grid;
  place-items: center;
  width: 2.5rem;
  height: 2.5rem;
  border-radius: var(--radio-icono);
  background: var(--superficie-2);
}
.pendiente .numero {
  font-size: 1.5rem;
  font-weight: 700;
  line-height: 1;
}
.pendiente .texto {
  font-size: 0.9rem;
  color: var(--texto-suave);
}
.al-dia,
.fila-link {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  margin: 0;
}
.al-dia :deep(svg) {
  color: var(--marca);
}
.fila-link {
  width: 100%;
  font: inherit;
  color: var(--texto);
  text-align: left;
  cursor: pointer;
}
.cifras {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  text-align: center;
}
.cifras button {
  background: none;
  border: 0;
  font: inherit;
  color: var(--texto-suave);
  cursor: pointer;
  display: grid;
}
.cifras strong {
  font-size: 1.5rem;
  color: var(--texto);
}
.turnos {
  list-style: none;
  margin: 0;
  display: grid;
  gap: 0;
}
.turnos li {
  display: grid;
  grid-template-columns: 3.2rem minmax(0, 1fr) auto;
  align-items: center;
  gap: 0.6rem;
  padding: 0.55rem 0;
  border-bottom: 1px solid var(--borde);
}
.turnos li:last-child {
  border-bottom: 0;
}
.turnos .hecho {
  opacity: 0.6;
}
.hora {
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}
.quien {
  display: grid;
}
.quien small {
  color: var(--texto-suave);
}
.vacio {
  margin: 0;
  color: var(--texto-suave);
}
</style>
