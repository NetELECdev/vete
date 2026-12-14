<script setup lang="ts">
interface Turno {
  id: string
  mascota_id: string
  servicio_id: string | null
  profesional_id: string | null
  inicio: string
  fin: string
  estado: string
  motivo: string | null
  notas: string | null
  mascota: { nombre: string; especie: string } | null
  servicio: { nombre: string; duracion_min: number } | null
  profesional: { nombre: string | null; email: string | null } | null
}
interface Opcion {
  id: string
  nombre: string
}

const props = defineProps<{ prestadorId: string; mascotaInicial?: string | null; conMensajes?: boolean }>()
const noLeidos = ref<Record<string, number>>({})
async function contarMensajes() {
  if (!props.conMensajes) return
  noLeidos.value = await useApi().get<Record<string, number>>(`/prestadores/${props.prestadorId}/chats/no-leidos`).catch(() => ({}))
}
onMounted(contarMensajes)
const emit = defineEmits<{ irAPacientes: [] }>()
const api = useApi()
const base = computed(() => `/prestadores/${props.prestadorId}`)

const dia = ref(fechaLocal(new Date()))
const turnos = ref<Turno[]>([])
const cargando = ref(false)
const error = ref('')

const pacientes = ref<Paciente[]>([])
const servicios = ref<(Opcion & { duracion_min: number; activo: boolean })[]>([])
const profesionales = ref<Opcion[]>([])

const form = ref<null | { id: string | null }>(null)
const d = reactive({ mascota_id: '', servicio_id: '', profesional_id: '', fecha: '', hora: '09:00', duracion_min: '', motivo: '', notas: '' })
const guardando = ref(false)
const errorForm = ref('')

const titulo = computed(() =>
  new Date(`${dia.value}T12:00:00`).toLocaleDateString('es-AR', { weekday: 'long', day: 'numeric', month: 'long' }),
)
const hora = (iso: string) => new Date(iso).toLocaleTimeString('es-AR', { hour: '2-digit', minute: '2-digit' })

function mover(dias: number) {
  const f = new Date(`${dia.value}T12:00:00`)
  f.setDate(f.getDate() + dias)
  dia.value = fechaLocal(f)
}

async function cargar() {
  cargando.value = true
  error.value = ''
  try {
    turnos.value = await api.get<Turno[]>(`${base.value}/turnos?desde=${dia.value}`)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar la agenda'
  } finally {
    cargando.value = false
  }
}

async function cargarOpciones() {
  const [p, s, eq] = await Promise.all([
    api.get<Paciente[]>(`${base.value}/pacientes`),
    api.get<(Opcion & { duracion_min: number; activo: boolean })[]>(`${base.value}/servicios`),
    api.get<{ miembros: { rol: string; activo: boolean; usuario: { id: string; nombre: string | null; email: string | null } | null }[] }>(
      `${base.value}/equipo`,
    ),
  ])
  pacientes.value = p
  servicios.value = s.filter((x) => x.activo)
  profesionales.value = eq.miembros
    .filter((m) => m.activo && m.usuario && (m.rol === 'titular' || m.rol === 'profesional'))
    .map((m) => ({ id: m.usuario!.id, nombre: m.usuario!.nombre || m.usuario!.email || 'Sin nombre' }))
}

async function abrir(t?: Turno, mascotaId?: string) {
  errorForm.value = ''
  if (!pacientes.value.length) await cargarOpciones().catch(() => {})
  form.value = { id: t?.id ?? null }
  Object.assign(d, {
    mascota_id: t?.mascota_id ?? mascotaId ?? '',
    servicio_id: t?.servicio_id ?? '',
    profesional_id: t?.profesional_id ?? (profesionales.value.length === 1 ? profesionales.value[0].id : ''),
    fecha: t ? fechaLocal(new Date(t.inicio)) : dia.value,
    hora: t ? hora(t.inicio) : '09:00',
    duracion_min: '',
    motivo: t?.motivo ?? '',
    notas: t?.notas ?? '',
  })
}

async function guardar() {
  guardando.value = true
  errorForm.value = ''
  const cuerpo = {
    mascota_id: d.mascota_id,
    servicio_id: d.servicio_id || null,
    profesional_id: d.profesional_id || null,
    inicio: new Date(`${d.fecha}T${d.hora}:00`).toISOString(),
    duracion_min: d.duracion_min ? Number(d.duracion_min) : null,
    motivo: d.motivo || null,
    notas: d.notas || null,
  }
  try {
    if (form.value?.id) await api.put(`${base.value}/turnos/${form.value.id}`, cuerpo)
    else await api.post(`${base.value}/turnos`, cuerpo)
    form.value = null
    dia.value = d.fecha
    await cargar()
  } catch (e) {
    errorForm.value = e instanceof Error ? e.message : 'No se pudo guardar el turno'
  } finally {
    guardando.value = false
  }
}

const cambios = ref(0)

async function estado(t: Turno, nuevo: string) {
  error.value = ''
  try {
    const r = await api.post<Turno>(`${base.value}/turnos/${t.id}/estado`, { estado: nuevo })
    turnos.value = turnos.value.map((x) => (x.id === r.id ? r : x))
    cambios.value++
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cambiar el estado'
  }
}

watch(dia, cargar)
onMounted(async () => {
  await cargar()
  if (props.mascotaInicial) abrir(undefined, props.mascotaInicial)
})
watch(
  () => props.mascotaInicial,
  (m) => m && abrir(undefined, m),
)

function yaEmpezo(inicio: string) {
  return new Date(inicio).getTime() <= Date.now()
}

function sePuedeAtender(inicio: string) {
  return new Date(inicio).getTime() <= Date.now() + 12 * 3600 * 1000
}
</script>

<template>
  <section class="formulario">
    <form v-if="form" class="tarjeta formulario" @submit.prevent="guardar">
      <h3>{{ form.id ? 'Cambiar turno' : 'Nuevo turno' }}</h3>
      <label class="campo">
        Paciente
        <select v-model="d.mascota_id" required>
          <option value="" disabled>Elegí la mascota</option>
          <option v-for="p in pacientes" :key="p.mascota.id" :value="p.mascota.id">
            {{ p.mascota.nombre }} ({{ p.tutor.nombre ?? 'sin tutor' }})
          </option>
        </select>
      </label>
      <p v-if="!pacientes.length" class="mensaje">
        Primero cargá el paciente. <button class="enlace" type="button" @click="emit('irAPacientes')">Ir a Pacientes</button>
      </p>
      <div class="fila">
        <label class="campo">
          Servicio
          <select v-model="d.servicio_id">
            <option value="">Sin servicio</option>
            <option v-for="s in servicios" :key="s.id" :value="s.id">{{ s.nombre }} ({{ s.duracion_min }} min)</option>
          </select>
        </label>
        <label class="campo">
          Profesional
          <select v-model="d.profesional_id">
            <option value="">Sin asignar</option>
            <option v-for="p in profesionales" :key="p.id" :value="p.id">{{ p.nombre }}</option>
          </select>
        </label>
      </div>
      <div class="fila">
        <label class="campo">
          Día
          <input v-model="d.fecha" type="date" required />
        </label>
        <label class="campo">
          Hora
          <input v-model="d.hora" type="time" step="300" required />
        </label>
      </div>
      <label class="campo">
        Motivo
        <input v-model="d.motivo" maxlength="300" placeholder="Ej.: control de vacunas" />
      </label>
      <p v-if="errorForm" class="mensaje error">{{ errorForm }}</p>
      <div class="acciones">
        <button class="boton" :disabled="guardando || !d.mascota_id">{{ guardando ? 'Guardando…' : 'Guardar turno' }}</button>
        <button class="boton secundario" type="button" @click="form = null">Cancelar</button>
      </div>
      <small class="nota">Al guardar se avisa al tutor por email y, si aceptó, por WhatsApp; y se programa un recordatorio 24 h antes.</small>
    </form>

    <template v-else>
      <TutoresParaCalificar :key="cambios" :prestador-id="prestadorId" />
      <div class="navegacion">
        <button class="boton secundario" type="button" aria-label="Día anterior" @click="mover(-1)">‹</button>
        <div class="dia">
          <strong>{{ titulo }}</strong>
          <input v-model="dia" type="date" aria-label="Elegir día" />
        </div>
        <button class="boton secundario" type="button" aria-label="Día siguiente" @click="mover(1)">›</button>
      </div>
      <button class="boton" type="button" @click="abrir()">Nuevo turno</button>
      <p v-if="error" class="mensaje error">{{ error }}</p>
      <p v-if="cargando" class="mensaje">Cargando…</p>
      <p v-else-if="!turnos.length" class="mensaje">No hay turnos este día.</p>
      <article v-for="t in turnos" :key="t.id" class="tarjeta turno" :data-estado="t.estado">
        <div class="hora">{{ hora(t.inicio) }}</div>
        <div class="detalle">
          <strong>{{ t.mascota?.nombre }}</strong>
          <small>{{ [t.servicio?.nombre, t.motivo].filter(Boolean).join(' · ') || 'Sin motivo' }}</small>
          <small v-if="t.profesional">Con {{ t.profesional.nombre || t.profesional.email }}</small>
          <div class="acciones">
            <NuxtLink v-if="t.estado === 'atendido'" class="enlace" :to="`/paciente/${prestadorId}/${t.mascota_id}`">Ver historia</NuxtLink>
            <span class="estado">{{ ESTADOS_TURNO[t.estado] ?? t.estado }}</span>
            <CalificarTutor v-if="['atendido', 'ausente'].includes(t.estado)" :prestador-id="prestadorId" tipo="turno" :ref-id="t.id" />
            <NuxtLink v-if="conMensajes && ['pedido', 'confirmado', 'atendido'].includes(t.estado)" class="enlace" :to="`/paseo/${t.id}`">
              Paseo GPS
            </NuxtLink>
            <NuxtLink v-if="conMensajes && ['pedido', 'confirmado', 'atendido'].includes(t.estado)" class="enlace" :to="`/chat/turno/${t.id}`">
              Mensajes<template v-if="noLeidos[`turno:${t.id}`]"> ({{ noLeidos[`turno:${t.id}`] }})</template>
            </NuxtLink>
            <template v-if="t.estado === 'pedido' || t.estado === 'confirmado'">
              <button v-if="t.estado === 'pedido'" class="enlace" type="button" @click="estado(t, 'confirmado')">Confirmar</button>
              <button v-if="conMensajes && yaEmpezo(t.inicio)" class="enlace" type="button" @click="estado(t, 'atendido')">
                Hecho
              </button>
              <NuxtLink
                v-else-if="!conMensajes && sePuedeAtender(t.inicio)"
                class="enlace"
                :to="{ path: `/paciente/${prestadorId}/${t.mascota_id}`, query: { turno: t.id, motivo: t.motivo || t.servicio?.nombre || '' } }"
              >
                Atender
              </NuxtLink>
              <button class="enlace" type="button" @click="estado(t, 'ausente')">No vino</button>
              <button class="enlace" type="button" @click="abrir(t)">Cambiar</button>
              <button class="enlace peligro" type="button" @click="estado(t, 'cancelado')">Cancelar</button>
            </template>
          </div>
        </div>
      </article>
    </template>
  </section>
</template>

<style scoped>
h3 {
  margin: 0;
  font-size: 1rem;
  color: var(--accion);
}
.navegacion {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}
.dia {
  flex: 1;
  display: grid;
  justify-items: center;
  gap: 0.25rem;
  text-transform: capitalize;
}
.dia input {
  font: inherit;
  font-size: 0.85rem;
  border: 1px solid var(--borde);
  border-radius: 6px;
  padding: 0.2rem 0.4rem;
  background: var(--superficie);
  color: var(--texto);
}
.turno {
  display: flex;
  gap: 1rem;
  border-left: 5px solid var(--borde);
}
.turno[data-estado='pedido'] {
  border-left-color: var(--turno-pedido);
}
.turno[data-estado='confirmado'] {
  border-left-color: var(--turno-confirmado);
}
.turno[data-estado='atendido'] {
  border-left-color: var(--turno-atendido);
  opacity: 0.8;
}
.turno[data-estado='ausente'],
.turno[data-estado='cancelado'] {
  border-left-color: var(--turno-cancelado);
  opacity: 0.6;
}
.hora {
  font-weight: 700;
  font-size: 1.1rem;
  color: var(--accion);
  min-width: 3.2rem;
}
.detalle {
  display: grid;
  gap: 0.15rem;
  flex: 1;
}
.detalle small {
  color: var(--texto-suave);
}
.acciones {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
  align-items: center;
  margin-top: 0.35rem;
  font-size: 0.9rem;
}
.estado {
  font-size: 0.75rem;
  font-weight: 600;
  padding: 0.1rem 0.5rem;
  border-radius: 999px;
  background: var(--acento-suave);
  color: var(--accion);
}
.peligro {
  color: var(--peligro);
}
.nota {
  color: var(--texto-suave);
  font-size: 0.8rem;
}
</style>
