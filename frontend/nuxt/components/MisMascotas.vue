<script setup lang="ts">
interface MiMascota {
  id: string
  nombre: string
  especie: string
  raza: string | null
  mi_rol: string
  foto: string | null
}
interface MiTurno {
  id: string
  inicio: string
  estado: string
  mascota: { id: string; nombre: string } | null
  negocio: { id: string; nombre: string; direccion: string | null; tipo?: string } | null
  servicio: { nombre: string } | null
}

const api = useApi()
const mascotas = ref<MiMascota[] | null>(null)
const enMemoria = ref<(MiMascota & { fallecida_en: string })[]>([])
const turnos = ref<MiTurno[]>([])
const noLeidos = ref<Record<string, number>>({})
const tomas = ref<Toma[]>([])

async function cargarTomas() {
  tomas.value = await api.get<Toma[]>('/mis-cuidados/hoy').catch(() => [])
}
const error = ref('')
const ruta = useRoute()
/** Desde el primer ingreso llega con ?nueva=1 (y ?luego=negocio si también tiene un negocio). */
const agregando = ref(ruta.query.nueva === '1')
const guardando = ref(false)
const errorForm = ref('')

async function cargar() {
  try {
    const [m, t] = await Promise.all([api.get<MiMascota[]>('/mis-mascotas'), api.get<MiTurno[]>('/mis-turnos')])
    api.get<(MiMascota & { fallecida_en: string })[]>('/mis-mascotas-en-memoria').then((r) => (enMemoria.value = r)).catch(() => {})
    mascotas.value = m
    turnos.value = t
    if (t.some((x) => ['paseador', 'guarderia'].includes(x.negocio?.tipo ?? ''))) {
      noLeidos.value = await api.get<Record<string, number>>('/mis-chats/no-leidos').catch(() => ({}))
    }
    await cargarTomas()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudieron cargar tus mascotas'
  }
}

async function guardar(cuerpo: Record<string, unknown>) {
  guardando.value = true
  errorForm.value = ''
  try {
    const nueva = await api.post<{ id: string }>('/mis-mascotas', cuerpo)
    await navigateTo(ruta.query.luego === 'negocio' ? '/negocio/nuevo?primera=1' : `/mascota/${nueva.id}`)
  } catch (e) {
    errorForm.value = e instanceof Error ? e.message : 'No se pudo guardar'
  } finally {
    guardando.value = false
  }
}

const icono: Record<string, string> = { perro: 'dog', gato: 'cat', ave: 'feather', conejo: 'carrot', roedor: 'cheese', reptil: 'dragon', otro: 'paw' }

onMounted(cargar)
</script>

<template>
  <div class="formulario">
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-else-if="!mascotas" class="mensaje">Cargando…</p>
    <template v-else>
      <section v-if="tomas.length" class="formulario">
        <h3>Para hoy</h3>
        <TomasHoy :tomas="tomas" con-mascota @cambio="cargarTomas" />
      </section>

      <section v-if="turnos.length" class="formulario">
        <h3>Próximos turnos</h3>
        <div v-for="t in turnos" :key="t.id" class="con-chat">
          <NuxtLink :to="`/mascota/${t.mascota?.id}?ver=turnos`" class="tarjeta turno">
            <strong>{{ fechaHora(t.inicio) }}</strong>
            <span>{{ t.mascota?.nombre }} · {{ t.servicio?.nombre ?? 'Turno' }} · {{ t.negocio?.nombre }}</span>
          </NuxtLink>
          <NuxtLink v-if="['paseador', 'guarderia'].includes(t.negocio?.tipo ?? '')" class="chat" :to="`/paseo/${t.id}`">
            <Icono nombre="map-pin" /> Ver paseo
          </NuxtLink>
          <NuxtLink v-if="['paseador', 'guarderia'].includes(t.negocio?.tipo ?? '')" class="chat" :to="`/chat/turno/${t.id}`">
            <Icono nombre="message-circle" /> Mensajes<template v-if="noLeidos[`turno:${t.id}`]"> ({{ noLeidos[`turno:${t.id}`] }})</template>
          </NuxtLink>
        </div>
      </section>

      <NuxtLink v-for="m in mascotas" :key="m.id" :to="`/mascota/${m.id}`" class="tarjeta mascota">
        <img v-if="m.foto" class="miniatura" :src="m.foto" alt="" />
        <span v-else class="icono" aria-hidden="true"><Icono :nombre="icono[m.especie] ?? 'paw'" /></span>
        <div>
          <strong>{{ m.nombre }}</strong>
          <small>{{ ESPECIES[m.especie] }}{{ m.raza ? ` · ${m.raza}` : '' }}{{ m.mi_rol !== 'titular' ? ' · compartida' : '' }}</small>
        </div>
      </NuxtLink>
      <details v-if="enMemoria.length" class="memoria">
        <summary><Icono nombre="candle" /> En memoria ({{ enMemoria.length }})</summary>
        <NuxtLink v-for="m in enMemoria" :key="m.id" :to="`/mascota/${m.id}?ver=memorial`" class="tarjeta mascota recordada">
          <img v-if="m.foto" class="miniatura" :src="m.foto" alt="" />
          <span v-else class="icono" aria-hidden="true"><Icono :nombre="icono[m.especie] ?? 'paw'" /></span>
          <div>
            <strong>{{ m.nombre }}</strong>
            <small>{{ fechaCorta(m.fallecida_en) }}</small>
          </div>
        </NuxtLink>
      </details>
      <p v-if="!mascotas.length && !agregando" class="mensaje">
        Cargá a tu mascota para tener su libreta de vacunas, su peso y sus turnos en un solo lugar.
      </p>

      <MascotaForm v-if="agregando" :guardando="guardando" :error="errorForm" @guardar="guardar" @cancelar="agregando = false" />
      <button v-else class="boton secundario" type="button" @click="agregando = true">Agregar mascota</button>
    </template>
  </div>
</template>

<style scoped>
.memoria summary {
  cursor: pointer;
  color: var(--texto-suave);
  margin: 0.25rem 0 0.5rem;
}
.recordada {
  opacity: 0.8;
  margin-bottom: 0.5rem;
}
.con-chat {
  display: grid;
  gap: 0.25rem;
}
.chat {
  justify-self: end;
  font-size: 0.9rem;
  color: var(--accion);
}
h3 {
  margin: 0;
  font-size: 0.95rem;
}
.mascota,
.turno {
  color: inherit;
  text-decoration: none;
}
.mascota {
  display: flex;
  gap: 0.75rem;
  align-items: center;
}
.mascota small {
  display: block;
  color: var(--texto-suave);
}
.miniatura {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  object-fit: cover;
}
.icono {
  font-size: 1.75rem;
}
.turno {
  display: grid;
  gap: 0.15rem;
  border-left: 4px solid var(--destacado);
}
.turno span {
  font-size: 0.9rem;
  color: var(--texto-suave);
}
</style>
