<script setup lang="ts">
useHead({
  title: 'Asistente de cuidados · Vete',
  meta: [{ name: 'description', content: 'Preguntale al asistente de Vete sobre alimentación, paseos, comportamiento y cuidados de tu mascota.' }],
})

interface Mensaje {
  rol: 'usuario' | 'asistente'
  texto: string
}
interface MascotaCorta {
  id: string
  nombre: string
}

const CLAVE = 'vete_asistente'
const EJEMPLOS = [
  '¿Cuántas veces por día tiene que comer un cachorro?',
  '¿Cómo lo acostumbro a quedarse solo en casa?',
  '¿Qué cuidados necesita en los días de mucho calor?',
  '¿Cómo preparo a mi gato para un viaje en auto?',
]

const api = useApi()
const sesion = useSesion()
const route = useRoute()
const conSesion = ref(false)
const activo = ref(true)
const restantes = ref<number | null>(null)
const mascotas = ref<MascotaCorta[]>([])
const mascotaId = ref('')
const mensajes = ref<Mensaje[]>([])
const pregunta = ref('')
const enviando = ref(false)
const error = ref('')
const lista = ref<HTMLElement | null>(null)
const listo = ref(false)

function guardar() {
  sessionStorage.setItem(CLAVE, JSON.stringify({ mascotaId: mascotaId.value, mensajes: mensajes.value }))
}

async function bajar() {
  await nextTick()
  lista.value?.lastElementChild?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

async function enviar(texto?: string) {
  const t = (texto ?? pregunta.value).trim()
  if (!t || enviando.value) return
  error.value = ''
  mensajes.value.push({ rol: 'usuario', texto: t })
  pregunta.value = ''
  enviando.value = true
  bajar()
  try {
    const r = await api.post<{ texto: string; restantes: number }>('/asistente', {
      mensajes: mensajes.value.slice(-20),
      mascota_id: mascotaId.value || null,
    })
    mensajes.value.push({ rol: 'asistente', texto: r.texto })
    restantes.value = r.restantes
    guardar()
    bajar()
  } catch (e) {
    mensajes.value.pop()
    pregunta.value = t
    error.value = e instanceof Error ? e.message : 'No se pudo enviar'
  } finally {
    enviando.value = false
  }
}

function nueva() {
  mensajes.value = []
  error.value = ''
  guardar()
}

function teclado(e: KeyboardEvent) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    enviar()
  }
}

watch(mascotaId, () => {
  if (listo.value) nueva()
})

onMounted(async () => {
  conSesion.value = !!sesion.leer()
  if (typeof route.query.q === 'string') pregunta.value = route.query.q.slice(0, 1500)
  if (!conSesion.value) return
  try {
    const guardado = JSON.parse(sessionStorage.getItem(CLAVE) ?? 'null')
    if (guardado && Array.isArray(guardado.mensajes)) mensajes.value = guardado.mensajes
    const pedida = route.query.mascota
    const inicial = esUuid(pedida) ? String(pedida) : guardado?.mascotaId ?? ''
    const [estado, mias] = await Promise.all([
      api.get<{ activo: boolean; restantes: number }>('/asistente/estado'),
      api.get<MascotaCorta[]>('/mis-mascotas'),
    ])
    activo.value = estado.activo
    restantes.value = estado.restantes
    mascotas.value = mias
    if (inicial && mias.some((m) => m.id === inicial)) {
      if (inicial !== guardado?.mascotaId) mensajes.value = []
      mascotaId.value = inicial
    }
    await nextTick()
    listo.value = true
    guardar()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
  }
})
</script>

<template>
  <main class="pagina">
    <h1>Asistente de cuidados</h1>
    <p class="mensaje subtitulo">
      Preguntá sobre alimentación, paseos, comportamiento, adaptación y cuidados del día a día. Responde una inteligencia artificial: puede
      equivocarse y no reemplaza a tu veterinaria. No diagnostica ni indica medicamentos.
    </p>

    <NuxtLink to="/guias" class="tarjeta urgencia">
      <Icono nombre="first-aid-kit" tam="28" /> <span><strong>¿Es una urgencia?</strong><small>Andá ya a una guardia veterinaria. Mirá los primeros auxilios mientras llegás.</small></span>
    </NuxtLink>

    <section v-if="!conSesion" class="tarjeta formulario">
      <p>Para usar el asistente tenés que ingresar con tu cuenta. Es gratis.</p>
      <NuxtLink class="boton" :to="{ path: '/ingresar', query: { volver: '/asistente' } }">Ingresar</NuxtLink>
    </section>

    <template v-else>
      <p v-if="!activo" class="mensaje error">El asistente no está disponible por ahora.</p>

      <div class="tarjeta fila controles">
        <label v-if="mascotas.length" class="campo">
          Sobre
          <select v-model="mascotaId">
            <option value="">Cualquier mascota</option>
            <option v-for="m in mascotas" :key="m.id" :value="m.id">{{ m.nombre }}</option>
          </select>
        </label>
        <small v-if="restantes !== null" class="mensaje">Te quedan {{ restantes }} preguntas hoy.</small>
        <button v-if="mensajes.length" class="enlace" type="button" @click="nueva">Empezar de nuevo</button>
      </div>
      <p v-if="mascotaId" class="mensaje nota">
        El asistente usa los datos básicos de la ficha (especie, raza, edad, peso y alergias) para responder mejor. No ve la historia clínica.
      </p>

      <div v-if="!mensajes.length && activo" class="ejemplos">
        <button v-for="e in EJEMPLOS" :key="e" type="button" class="boton secundario" :disabled="enviando" @click="enviar(e)">{{ e }}</button>
      </div>

      <div ref="lista" class="chat">
        <div v-for="(m, i) in mensajes" :key="i" :class="['globo', m.rol]">{{ m.texto }}</div>
        <div v-if="enviando" class="globo asistente pensando">Pensando…</div>
      </div>

      <p v-if="error" class="mensaje error">{{ error }}</p>

      <form v-if="activo" class="tarjeta entrada" @submit.prevent="enviar()">
        <textarea
          v-model="pregunta"
          rows="2"
          maxlength="1500"
          placeholder="Escribí tu pregunta…"
          :disabled="enviando || restantes === 0"
          @keydown="teclado"
        />
        <button class="boton" type="submit" :disabled="enviando || !pregunta.trim() || restantes === 0">Enviar</button>
      </form>
      <p class="mensaje nota">La conversación no se guarda: se borra al cerrar esta pestaña.</p>
    </template>
  </main>
</template>

<style scoped>
.subtitulo,
.nota {
  color: var(--texto-suave);
}
.nota {
  font-size: 0.85rem;
}
.urgencia {
  display: flex;
  gap: 0.75rem;
  align-items: center;
  font-size: 1.6rem;
  color: inherit;
  text-decoration: none;
  border-left: 4px solid var(--peligro);
}
.urgencia span {
  display: grid;
  font-size: 1rem;
}
.urgencia small {
  color: var(--texto-suave);
}
.controles {
  flex-wrap: wrap;
  align-items: center;
}
.ejemplos {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin: 1rem 0;
}
.ejemplos .boton {
  text-align: left;
  white-space: normal;
}
.chat {
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
  margin: 1rem 0;
}
.globo {
  max-width: 85%;
  padding: 0.6rem 0.85rem;
  border-radius: 12px;
  white-space: pre-line;
  line-height: 1.45;
}
.globo.usuario {
  align-self: flex-end;
  background: var(--accion);
  color: var(--accion-texto);
}
.globo.asistente {
  align-self: flex-start;
  background: var(--superficie, #fff);
  border: 1px solid var(--borde);
}
.pensando {
  color: var(--texto-suave);
  font-style: italic;
}
.entrada {
  display: flex;
  gap: 0.5rem;
  align-items: flex-end;
  position: sticky;
  bottom: calc(var(--alto-barra-inferior, 0px) + 0.5rem);
}
.entrada textarea {
  flex: 1;
  resize: vertical;
}
</style>
