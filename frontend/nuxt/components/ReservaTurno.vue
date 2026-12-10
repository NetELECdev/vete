<script setup lang="ts">
const props = defineProps<{
  prestadorId: string
  nombreNegocio: string
  servicios: ServicioPublico[]
  diasMaximos: number
}>()
const route = useRoute()
const api = useApi()
const sesion = useSesion()

const servicioId = ref(typeof route.query.servicio === 'string' ? route.query.servicio : '')
const fecha = ref('')
const horarios = ref<string[]>([])
const inicio = ref(typeof route.query.inicio === 'string' ? route.query.inicio : '')
const cargandoHorarios = ref(false)
const error = ref('')

const conSesion = ref(false)
const mascotas = ref<{ id: string; nombre: string; especie: string }[]>([])
const mascotaId = ref('')
const nueva = reactive({ nombre: '', especie: 'perro' })
const motivo = ref('')
const reservando = ref(false)
const listo = ref<null | { inicio: string; servicio: string; mascota: string }>(null)

const servicio = computed(() => props.servicios.find((s) => s.id === servicioId.value))
const dias = computed(() => {
  const out: { valor: string; texto: string }[] = []
  const hoy = new Date()
  for (let i = 0; i < Math.min(props.diasMaximos || 30, 21); i++) {
    const d = new Date(hoy)
    d.setDate(hoy.getDate() + i)
    out.push({
      valor: fechaLocal(d),
      texto: i === 0 ? 'Hoy' : i === 1 ? 'Mañana' : d.toLocaleDateString('es-AR', { weekday: 'short', day: 'numeric' }),
    })
  }
  return out
})
const hora = (iso: string) => new Date(iso).toLocaleTimeString('es-AR', { hour: '2-digit', minute: '2-digit' })
const fechaLarga = (iso: string) =>
  new Date(iso).toLocaleString('es-AR', { weekday: 'long', day: 'numeric', month: 'long', hour: '2-digit', minute: '2-digit' })

async function cargarHorarios() {
  if (!servicioId.value || !fecha.value) return
  cargandoHorarios.value = true
  error.value = ''
  horarios.value = []
  try {
    const r = await api.get<{ horarios: string[] }>(
      `/publico/prestadores/${props.prestadorId}/disponibilidad?servicio_id=${servicioId.value}&fecha=${fecha.value}`,
    )
    horarios.value = r.horarios
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudieron cargar los horarios'
  } finally {
    cargandoHorarios.value = false
  }
}

watch([servicioId, fecha], () => {
  inicio.value = ''
  cargarHorarios()
})

const volver = computed(() => ({
  path: route.path,
  query: { servicio: servicioId.value, inicio: inicio.value },
}))

async function prepararConfirmacion() {
  conSesion.value = !!sesion.leer()
  if (!conSesion.value) return
  try {
    mascotas.value = await api.get('/mis-mascotas')
    mascotaId.value = mascotas.value.length === 1 ? mascotas.value[0].id : mascotas.value.length ? '' : 'nueva'
  } catch {
    mascotaId.value = 'nueva'
  }
}

watch(inicio, (v) => v && prepararConfirmacion())

async function reservar() {
  reservando.value = true
  error.value = ''
  try {
    const r = await api.post<{ inicio: string; servicio: string; mascota: string }>('/reservas', {
      prestador_id: props.prestadorId,
      servicio_id: servicioId.value,
      inicio: inicio.value,
      mascota_id: mascotaId.value && mascotaId.value !== 'nueva' ? mascotaId.value : null,
      mascota_nueva: mascotaId.value === 'nueva' ? { nombre: nueva.nombre, especie: nueva.especie } : null,
      motivo: motivo.value || null,
    })
    listo.value = r
    navigateTo({ path: route.path }, { replace: true })
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo reservar'
    if (e instanceof ErrorApi && e.estado === 409) {
      inicio.value = ''
      cargarHorarios()
    }
  } finally {
    reservando.value = false
  }
}

onMounted(() => {
  if (inicio.value) {
    fecha.value = fechaLocal(new Date(inicio.value))
    const elegido = inicio.value
    nextTick(() => {
      inicio.value = elegido
      prepararConfirmacion()
    })
  }
})
</script>

<template>
  <section class="tarjeta formulario reserva">
    <template v-if="listo">
      <h3>¡Listo! Turno reservado</h3>
      <p>
        <strong>{{ listo.mascota }}</strong> · {{ listo.servicio }}<br />
        {{ fechaLarga(listo.inicio) }} en {{ nombreNegocio }}
      </p>
      <p class="mensaje">Te mandamos la confirmación por email y, si lo aceptaste, por WhatsApp. Te recordamos 24 h antes.</p>
    </template>

    <template v-else>
      <h3>Pedir turno</h3>
      <label class="campo">
        ¿Qué necesitás?
        <select v-model="servicioId">
          <option value="" disabled>Elegí un servicio</option>
          <option v-for="s in servicios" :key="s.id" :value="s.id">
            {{ s.nombre }} · {{ s.duracion_min }} min · {{ formatoPrecio(s.precio) }}
          </option>
        </select>
      </label>

      <div v-if="servicioId" class="chips" role="group" aria-label="Día">
        <button
          v-for="d in dias"
          :key="d.valor"
          type="button"
          class="chip"
          :class="{ activo: fecha === d.valor }"
          @click="fecha = d.valor"
        >
          {{ d.texto }}
        </button>
      </div>

      <template v-if="servicioId && fecha">
        <p v-if="cargandoHorarios" class="mensaje">Buscando horarios…</p>
        <p v-else-if="!horarios.length && !error" class="mensaje">No hay horarios libres ese día. Probá otro.</p>
        <div v-else class="chips" role="group" aria-label="Horario">
          <button
            v-for="h in horarios"
            :key="h"
            type="button"
            class="chip"
            :class="{ activo: inicio === h }"
            @click="inicio = h"
          >
            {{ hora(h) }}
          </button>
        </div>
      </template>

      <div v-if="inicio && servicio" class="confirmar">
        <p>
          <strong>{{ servicio.nombre }}</strong> el {{ fechaLarga(inicio) }}
        </p>
        <template v-if="!conSesion">
          <p class="mensaje">Para confirmar necesitás una cuenta. Ingresás y volvés acá con el turno elegido.</p>
          <NuxtLink class="boton" :to="{ path: '/ingresar', query: { volver: $router.resolve(volver).fullPath } }">
            Ingresar para confirmar
          </NuxtLink>
        </template>
        <template v-else>
          <label class="campo">
            ¿Para qué mascota?
            <select v-model="mascotaId">
              <option value="" disabled>Elegí</option>
              <option v-for="m in mascotas" :key="m.id" :value="m.id">{{ m.nombre }}</option>
              <option value="nueva">Otra mascota (cargarla ahora)</option>
            </select>
          </label>
          <div v-if="mascotaId === 'nueva'" class="fila">
            <label class="campo">
              Nombre
              <input v-model="nueva.nombre" maxlength="60" required />
            </label>
            <label class="campo">
              Especie
              <select v-model="nueva.especie">
                <option v-for="(e, clave) in ESPECIES" :key="clave" :value="clave">{{ e }}</option>
              </select>
            </label>
          </div>
          <label class="campo">
            Motivo (opcional)
            <input v-model="motivo" maxlength="300" />
          </label>
          <button
            class="boton"
            type="button"
            :disabled="reservando || !mascotaId || (mascotaId === 'nueva' && !nueva.nombre.trim())"
            @click="reservar"
          >
            {{ reservando ? 'Reservando…' : 'Confirmar turno' }}
          </button>
          <small class="nota">Los avisos te llegan al email y al celular de <NuxtLink to="/inicio">Mi cuenta</NuxtLink>.</small>
        </template>
      </div>
      <p v-if="error" class="mensaje error">{{ error }}</p>
    </template>
  </section>
</template>

<style scoped>
.reserva {
  margin-top: 1rem;
  border-top: 4px solid var(--acento);
}
h3 {
  margin: 0;
  color: var(--accion);
}
.chips {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
}
.chip {
  font: inherit;
  font-size: 0.9rem;
  padding: 0.4rem 0.75rem;
  border-radius: 999px;
  border: 1px solid var(--borde);
  background: var(--bg);
  color: var(--texto);
  cursor: pointer;
  text-transform: capitalize;
}
.chip.activo {
  background: var(--accion);
  border-color: var(--accion);
  color: var(--accion-texto);
}
.confirmar {
  display: grid;
  gap: 0.6rem;
  padding-top: 0.5rem;
  border-top: 1px solid var(--borde);
}
.confirmar p {
  margin: 0;
}
.nota {
  color: var(--texto-suave);
  font-size: 0.8rem;
}
</style>
