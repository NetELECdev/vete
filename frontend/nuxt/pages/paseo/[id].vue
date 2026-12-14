<script setup lang="ts">
definePageMeta({ middleware: 'auth' })

interface Resumen {
  id: string
  iniciado_en: string
  terminado_en: string | null
  distancia_m: number
  minutos: number
  puntos: number
  ultimo: { lat: number; lng: number; en: string } | null
}
interface Paseo {
  turno_id: string
  prestador_id: string
  lado: 'tutor' | 'negocio'
  mascota: string | null
  negocio: string | null
  servicio: string | null
  inicio: string
  estado_turno: string
  se_puede_empezar: boolean
  recorrido: Resumen | null
  puntos: { lat: number; lng: number; registrado_en: string }[]
}
interface Pendiente {
  lat: number
  lng: number
  precision: number
  en: string
}

const route = useRoute()
const api = useApi()
const id = computed(() => String(route.params.id))
const paseo = ref<Paseo | null>(null)
const error = ref('')
const aviso = ref('')
const grabando = ref(false)
const ocupado = ref(false)
const pendientes: Pendiente[] = []
let vigia: number | null = null
let envio: ReturnType<typeof setInterval> | undefined
let refresco: ReturnType<typeof setInterval> | undefined
let bloqueo: { release: () => Promise<void> } | null = null

const enCurso = computed(() => !!paseo.value?.recorrido && !paseo.value.recorrido.terminado_en)
const km = computed(() => ((paseo.value?.recorrido?.distancia_m ?? 0) / 1000).toFixed(2).replace('.', ','))
const base = computed(() => `/prestadores/${paseo.value?.prestador_id}/paseos/${id.value}`)

useHead(() => ({ title: paseo.value ? `Paseo de ${paseo.value.mascota} · Vete` : 'Paseo · Vete' }))

async function cargar() {
  if (!esUuid(id.value)) {
    error.value = 'No encontramos ese paseo'
    return
  }
  try {
    paseo.value = await api.get<Paseo>(`/paseos/${id.value}`)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
  }
}

async function actualizar() {
  if (!paseo.value || document.hidden) return
  const ultimo = paseo.value.puntos.at(-1)?.registrado_en
  try {
    const r = await api.get<Paseo>(`/paseos/${id.value}${ultimo ? `?desde=${encodeURIComponent(ultimo)}` : ''}`)
    paseo.value.recorrido = r.recorrido
    paseo.value.estado_turno = r.estado_turno
    if (r.puntos.length) paseo.value.puntos.push(...r.puntos)
    if (r.recorrido?.terminado_en) clearInterval(refresco)
  } catch {}
}

async function pedirBloqueo() {
  try {
    const nav = navigator as Navigator & { wakeLock?: { request: (t: 'screen') => Promise<{ release: () => Promise<void> }> } }
    if (nav.wakeLock && !document.hidden) bloqueo = await nav.wakeLock.request('screen')
  } catch {}
}

function alVolver() {
  if (grabando.value && !document.hidden) {
    pedirBloqueo()
    enviar()
  }
}

async function enviar() {
  if (!pendientes.length || !paseo.value) return
  const lote = pendientes.splice(0, 200)
  try {
    const r = await api.post<Resumen & { aceptados: number }>(`${base.value}/puntos`, { puntos: lote })
    paseo.value.recorrido = r
    await actualizar()
    aviso.value = ''
  } catch (e) {
    pendientes.unshift(...lote)
    aviso.value = e instanceof Error ? `No se pudo mandar la ubicación: ${e.message}. Se reintenta sola.` : ''
  }
}

function grabar() {
  if (!navigator.geolocation) {
    error.value = 'Este navegador no permite tomar la ubicación'
    return
  }
  grabando.value = true
  pedirBloqueo()
  vigia = navigator.geolocation.watchPosition(
    (pos) => {
      pendientes.push({
        lat: Number(pos.coords.latitude.toFixed(6)),
        lng: Number(pos.coords.longitude.toFixed(6)),
        precision: Math.round(pos.coords.accuracy),
        en: new Date(pos.timestamp).toISOString(),
      })
    },
    (err) => {
      aviso.value = err.code === err.PERMISSION_DENIED ? 'Sin permiso de ubicación: activalo en el navegador.' : 'No se pudo leer el GPS. Seguimos intentando.'
    },
    { enableHighAccuracy: true, maximumAge: 5000, timeout: 30000 },
  )
  envio = setInterval(enviar, 15000)
}

function dejarDeGrabar() {
  if (vigia !== null) navigator.geolocation.clearWatch(vigia)
  vigia = null
  clearInterval(envio)
  grabando.value = false
  bloqueo?.release().catch(() => {})
  bloqueo = null
}

async function empezar() {
  ocupado.value = true
  error.value = ''
  try {
    await api.post(`${base.value}/empezar`)
    await cargar()
    grabar()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo empezar'
  } finally {
    ocupado.value = false
  }
}

async function terminar() {
  ocupado.value = true
  error.value = ''
  try {
    await enviar()
    dejarDeGrabar()
    await api.post(`${base.value}/terminar`)
    await cargar()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo terminar'
  } finally {
    ocupado.value = false
  }
}

onMounted(async () => {
  await cargar()
  document.addEventListener('visibilitychange', alVolver)
  if (paseo.value?.lado === 'tutor' || !grabando.value) refresco = setInterval(actualizar, 15000)
})

onBeforeUnmount(() => {
  dejarDeGrabar()
  clearInterval(refresco)
  document.removeEventListener('visibilitychange', alVolver)
})
</script>

<template>
  <main class="pagina">
    <p v-if="error && !paseo" class="mensaje error">{{ error }}</p>
    <p v-else-if="!paseo" class="mensaje">Cargando…</p>
    <template v-else>
      <h1>Paseo de {{ paseo.mascota }}</h1>
      <p class="mensaje subtitulo">{{ paseo.servicio }} · {{ paseo.negocio }} · {{ fechaHora(paseo.inicio) }}</p>

      <div class="datos tarjeta">
        <div><small>Estado</small><strong>{{ !paseo.recorrido ? 'Sin empezar' : enCurso ? 'En curso' : 'Terminado' }}</strong></div>
        <div><small>Distancia</small><strong>{{ km }} km</strong></div>
        <div><small>Tiempo</small><strong>{{ paseo.recorrido?.minutos ?? 0 }} min</strong></div>
      </div>

      <MapaRecorrido v-if="paseo.puntos.length" :puntos="paseo.puntos" :seguir="enCurso" />
      <p v-else-if="enCurso" class="mensaje">Esperando la primera ubicación…</p>
      <p v-else-if="paseo.lado === 'tutor' && !paseo.recorrido" class="mensaje">
        Cuando empiece el paseo vas a ver el recorrido acá. Te avisamos por email.
      </p>

      <template v-if="paseo.lado === 'negocio'">
        <p v-if="aviso" class="mensaje">{{ aviso }}</p>
        <p v-if="error" class="mensaje error">{{ error }}</p>
        <div class="acciones">
          <button v-if="paseo.se_puede_empezar" class="boton" type="button" :disabled="ocupado" @click="empezar">Empezar paseo</button>
          <button v-if="enCurso && !grabando" class="boton" type="button" @click="grabar">Seguir grabando desde este celular</button>
          <button v-if="enCurso" class="boton secundario" type="button" :disabled="ocupado" @click="terminar">Terminar paseo</button>
        </div>
        <p v-if="paseo.se_puede_empezar || grabando" class="nota">
          Dejá esta pantalla abierta durante el paseo: el celular no manda la ubicación si cerrás la página o se bloquea la
          pantalla. Al empezar, el tutor recibe un email para seguirlo.
        </p>
        <p v-else-if="!paseo.recorrido" class="nota">El paseo se puede empezar desde 30 minutos antes del turno.</p>
      </template>

      <NuxtLink class="enlace volver" :to="`/chat/turno/${paseo.turno_id}`"><Icono nombre="message-circle" /> Mensajes del turno</NuxtLink>
    </template>
  </main>
</template>

<style scoped>
.subtitulo {
  color: var(--texto-suave);
  margin: -0.75rem 0 1rem;
}
.datos {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 0.5rem;
  margin-bottom: 0.75rem;
}
.datos div {
  display: grid;
}
.datos small {
  color: var(--texto-suave);
}
.datos strong {
  font-size: 1.15rem;
}
.acciones {
  display: flex;
  gap: 0.75rem;
  flex-wrap: wrap;
  margin-top: 0.75rem;
}
.nota {
  color: var(--texto-suave);
  font-size: 0.9rem;
}
.volver {
  display: inline-block;
  margin-top: 1rem;
  color: var(--accion);
}
</style>
