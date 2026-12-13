<script setup lang="ts">
interface Disponibilidad {
  disponible: boolean
  lugares: number | null
  unidades: number
  unidad: 'noche' | 'dia'
  precio_unitario: number | null
  precio_total: number | null
}

const props = defineProps<{ prestadorId: string; nombreNegocio: string; servicios: ServicioPublico[]; especies: string[] }>()
const route = useRoute()
const api = useApi()
const sesion = useSesion()

const servicioId = ref(typeof route.query.estadia === 'string' ? route.query.estadia : props.servicios[0]?.id ?? '')
const servicio = computed(() => props.servicios.find((s) => s.id === servicioId.value))
const porNoche = computed(() => servicio.value?.unidad_precio === 'noche')
const hoy = fechaLocal(new Date())
const desde = ref(typeof route.query.desde === 'string' ? route.query.desde : '')
const hasta = ref(typeof route.query.hasta === 'string' ? route.query.hasta : '')
const disp = ref<Disponibilidad | null>(null)
const consultando = ref(false)
const error = ref('')
const conSesion = ref(false)
const mascotas = ref<{ id: string; nombre: string; especie: string }[]>([])
const mascotaId = ref('')
const notas = ref('')
const enviando = ref(false)
const listo = ref(false)

const aptas = computed(() => mascotas.value.filter((m) => !props.especies.length || props.especies.includes(m.especie)))
const volver = computed(() => ({ path: route.path, query: { estadia: servicioId.value, desde: desde.value, hasta: hasta.value } }))

async function consultar() {
  disp.value = null
  error.value = ''
  if (!servicioId.value || !desde.value || !hasta.value) return
  consultando.value = true
  try {
    const q = new URLSearchParams({ servicio_id: servicioId.value, desde: desde.value, hasta: hasta.value })
    disp.value = await api.get<Disponibilidad>(`/publico/prestadores/${props.prestadorId}/estadias/disponibilidad?${q}`)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo consultar'
  } finally {
    consultando.value = false
  }
}

async function enviar() {
  if (!mascotaId.value) {
    error.value = 'Elegí la mascota'
    return
  }
  enviando.value = true
  error.value = ''
  try {
    await api.post('/estadias', {
      prestador_id: props.prestadorId,
      servicio_id: servicioId.value,
      mascota_id: mascotaId.value,
      desde: desde.value,
      hasta: hasta.value,
      notas: notas.value.trim() || null,
    })
    listo.value = true
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo enviar el pedido'
  } finally {
    enviando.value = false
  }
}

watch(servicioId, () => {
  if (porNoche.value && desde.value && hasta.value && hasta.value <= desde.value) hasta.value = ''
  consultar()
})
watch([desde, hasta], consultar)

onMounted(async () => {
  conSesion.value = !!sesion.leer()
  if (desde.value && hasta.value) consultar()
  if (conSesion.value) {
    mascotas.value = await api.get<{ id: string; nombre: string; especie: string }[]>('/mis-mascotas').catch(() => [])
    if (aptas.value.length === 1) mascotaId.value = aptas.value[0]!.id
  }
})
</script>

<template>
  <section class="tarjeta formulario">
    <template v-if="listo">
      <strong>¡Pedido enviado!</strong>
      <span>{{ nombreNegocio }} tiene que confirmarlo. Te avisamos por email y lo seguís desde Mi cuenta.</span>
      <NuxtLink class="boton secundario" to="/inicio#estadias">Ver mis reservas</NuxtLink>
    </template>
    <template v-else>
      <h2>Reservar estadía</h2>
      <label class="campo">
        Servicio
        <select v-model="servicioId">
          <option v-for="s in servicios" :key="s.id" :value="s.id">
            {{ s.nombre }} · {{ formatoPrecio(s.precio) }}{{ s.precio !== null ? POR_UNIDAD[s.unidad_precio ?? 'servicio'] : '' }}
          </option>
        </select>
      </label>
      <div class="fila">
        <label class="campo">
          {{ porNoche ? 'Llegada' : 'Desde' }}
          <input v-model="desde" type="date" :min="hoy" />
        </label>
        <label class="campo">
          {{ porNoche ? 'Salida' : 'Hasta (incluido)' }}
          <input v-model="hasta" type="date" :min="desde || hoy" />
        </label>
      </div>

      <p v-if="consultando" class="mensaje">Consultando lugares…</p>
      <template v-else-if="disp">
        <p v-if="!disp.disponible" class="mensaje error">No quedan lugares para esas fechas. Probá con otras.</p>
        <p v-else class="resumen">
          {{ disp.unidades }} {{ disp.unidad === 'noche' ? (disp.unidades === 1 ? 'noche' : 'noches') : disp.unidades === 1 ? 'día' : 'días' }}
          <template v-if="disp.precio_total !== null"> · {{ formatoPrecio(disp.precio_total) }} estimado</template>
          <small v-if="disp.lugares !== null && disp.lugares <= 2"> · quedan {{ disp.lugares }} lugar{{ disp.lugares === 1 ? '' : 'es' }}</small>
        </p>
      </template>

      <template v-if="disp?.disponible">
        <template v-if="conSesion">
          <label v-if="aptas.length" class="campo">
            Mascota
            <select v-model="mascotaId">
              <option value="" disabled>Elegí</option>
              <option v-for="m in aptas" :key="m.id" :value="m.id">{{ m.nombre }}</option>
            </select>
          </label>
          <p v-else class="mensaje">
            {{ mascotas.length ? 'Ninguna de tus mascotas es de una especie que reciban acá.' : 'Primero cargá tu mascota en' }}
            <NuxtLink v-if="!mascotas.length" to="/inicio">Mi cuenta</NuxtLink>
          </p>
          <label class="campo">
            Indicaciones (opcional)
            <textarea v-model="notas" maxlength="1000" rows="3" placeholder="Comida, medicación, horarios, cómo se lleva con otros animales…" />
          </label>
          <small class="nota">El pago se arregla directamente con el lugar. Vete no cobra nada.</small>
          <button class="boton" type="button" :disabled="enviando || !aptas.length" @click="enviar">
            {{ enviando ? 'Enviando…' : 'Pedir reserva' }}
          </button>
        </template>
        <NuxtLink v-else class="boton" :to="{ path: '/ingresar', query: { volver: $router.resolve(volver).fullPath } }">
          Ingresá para pedir la reserva
        </NuxtLink>
      </template>
      <p v-if="error" class="mensaje error">{{ error }}</p>
    </template>
  </section>
</template>

<style scoped>
h2 {
  font-size: 1rem;
  color: var(--accion);
  margin: 0;
}
.resumen {
  margin: 0;
  font-weight: 600;
}
.resumen small {
  color: var(--aviso);
}
.nota {
  color: var(--texto-suave);
}
</style>
