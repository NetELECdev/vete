<script setup lang="ts">
definePageMeta({ middleware: 'auth' })

interface Mensaje {
  id: string
  lado: 'tutor' | 'negocio'
  texto: string | null
  foto: string | null
  leido_en: string | null
  creado_en: string
  autor: string | null
  mio: boolean
}
interface Chat {
  tipo: string
  id: string
  prestador_id: string
  lado: 'tutor' | 'negocio'
  abierta: boolean
  mascota: string | null
  negocio: string | null
  detalle: string
  mensajes: Mensaje[]
}

const route = useRoute()
const api = useApi()
const archivos = useArchivos()
const chat = ref<Chat | null>(null)
const error = ref('')
const texto = ref('')
const enviando = ref(false)
const lista = ref<HTMLElement | null>(null)
const entradaFoto = ref<HTMLInputElement | null>(null)
let reloj: ReturnType<typeof setInterval> | undefined

const tipo = computed(() => String(route.params.tipo))
const id = computed(() => String(route.params.id))
const volver = computed(() => {
  if (!chat.value) return '/inicio'
  if (chat.value.lado === 'tutor') return chat.value.tipo === 'estadia' ? '/inicio#estadias' : '/inicio'
  return `/negocio/${chat.value.prestador_id}${chat.value.tipo === 'estadia' ? '?ver=estadias' : ''}`
})

useHead(() => ({ title: chat.value ? `Mensajes · ${chat.value.mascota}` : 'Mensajes · Vete' }))

function bajar() {
  nextTick(() => lista.value?.scrollTo({ top: lista.value.scrollHeight }))
}

async function cargar() {
  if (!['estadia', 'turno'].includes(tipo.value) || !esUuid(id.value)) {
    error.value = 'No encontramos esa conversación'
    return
  }
  try {
    chat.value = await api.get<Chat>(`/chats/${tipo.value}/${id.value}`)
    bajar()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
  }
}

async function actualizar() {
  if (!chat.value || document.hidden) return
  const ultimo = chat.value.mensajes.at(-1)?.creado_en
  const q = ultimo ? `?desde=${encodeURIComponent(ultimo)}` : ''
  try {
    const r = await api.get<Chat>(`/chats/${tipo.value}/${id.value}${q}`)
    const ya = new Set(chat.value.mensajes.map((m) => m.id))
    const nuevos = r.mensajes.filter((m) => !ya.has(m.id))
    chat.value.abierta = r.abierta
    if (nuevos.length) {
      chat.value.mensajes.push(...nuevos)
      bajar()
    }
  } catch {}
}

async function enviar(fotoRuta: string | null = null) {
  if (!chat.value || (!texto.value.trim() && !fotoRuta)) return
  enviando.value = true
  error.value = ''
  try {
    const m = await api.post<Mensaje>(`/chats/${tipo.value}/${id.value}`, {
      texto: fotoRuta ? null : texto.value,
      foto_ruta: fotoRuta,
    })
    chat.value.mensajes.push(m)
    if (!fotoRuta) texto.value = ''
    bajar()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo mandar'
  } finally {
    enviando.value = false
  }
}

async function elegirFoto(ev: Event) {
  const archivo = (ev.target as HTMLInputElement).files?.[0]
  if (!archivo) return
  enviando.value = true
  error.value = ''
  try {
    const ruta = await archivos.subirFotoChat(archivo, tipo.value, id.value)
    await enviar(ruta)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo mandar la foto'
    enviando.value = false
  } finally {
    if (entradaFoto.value) entradaFoto.value.value = ''
  }
}

function teclado(ev: KeyboardEvent) {
  if (ev.key === 'Enter' && !ev.shiftKey) {
    ev.preventDefault()
    enviar()
  }
}

const hora = (iso: string) =>
  new Date(iso).toLocaleString('es-AR', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })

onMounted(async () => {
  await cargar()
  reloj = setInterval(actualizar, 8000)
})
onBeforeUnmount(() => clearInterval(reloj))
</script>

<template>
  <main class="pagina chat-pagina">
    <p v-if="error && !chat" class="mensaje error">{{ error }}</p>
    <p v-else-if="!chat" class="mensaje">Cargando…</p>
    <template v-else>
      <NuxtLink :to="volver" class="volver">← Volver</NuxtLink>
      <h1>{{ chat.mascota }}</h1>
      <p class="mensaje subtitulo">{{ chat.lado === 'tutor' ? chat.negocio : 'Con el tutor' }} · {{ chat.detalle }}</p>

      <div ref="lista" class="lista">
        <p v-if="!chat.mensajes.length" class="vacio">
          {{ chat.lado === 'tutor' ? 'Escribile al lugar: dudas, indicaciones o lo que necesites.' : 'Mandale novedades y fotos al tutor.' }}
        </p>
        <div v-for="m in chat.mensajes" :key="m.id" class="burbuja" :class="{ mia: m.mio }">
          <a v-if="m.foto" :href="m.foto" target="_blank" rel="noopener">
            <img :src="m.foto" alt="Foto enviada" loading="lazy" />
          </a>
          <p v-if="m.texto">{{ m.texto }}</p>
          <small>
            {{ m.mio ? '' : `${m.autor ?? ''} · ` }}{{ hora(m.creado_en) }}<template v-if="m.mio && m.leido_en"> · visto</template>
          </small>
        </div>
      </div>

      <p v-if="error" class="mensaje error">{{ error }}</p>
      <form v-if="chat.abierta" class="escribir" @submit.prevent="enviar()">
        <button class="foto" type="button" :disabled="enviando" aria-label="Mandar foto" @click="entradaFoto?.click()"><Icono nombre="camera" tam="22" /></button>
        <input ref="entradaFoto" type="file" accept="image/jpeg,image/png,image/webp" hidden @change="elegirFoto" />
        <textarea v-model="texto" rows="1" maxlength="2000" placeholder="Escribí un mensaje" aria-label="Mensaje" @keydown="teclado" />
        <button class="boton" :disabled="enviando || !texto.trim()">Enviar</button>
      </form>
      <p v-else class="mensaje">La conversación está cerrada: la reserva terminó o se canceló.</p>
    </template>
  </main>
</template>

<style scoped>
.chat-pagina {
  display: flex;
  flex-direction: column;
  min-height: calc(100dvh - 4rem);
}
.volver {
  color: var(--accion);
  font-size: 0.9rem;
}
.subtitulo {
  color: var(--texto-suave);
  margin: -0.75rem 0 0.75rem;
}
.lista {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  padding: 0.75rem;
  background: var(--superficie);
  border: 1px solid var(--borde);
  border-radius: var(--radio);
  min-height: 50dvh;
  max-height: 65dvh;
}
.vacio {
  color: var(--texto-suave);
  text-align: center;
  margin: auto;
}
.burbuja {
  max-width: 78%;
  align-self: flex-start;
  background: var(--bg);
  border-radius: 12px 12px 12px 4px;
  padding: 0.45rem 0.7rem;
}
.burbuja.mia {
  align-self: flex-end;
  background: var(--acento-suave);
  color: var(--destacado-texto);
  border-radius: 12px 12px 4px 12px;
}
.burbuja p {
  margin: 0;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
.burbuja img {
  display: block;
  max-width: 100%;
  max-height: 260px;
  border-radius: var(--radio-control);
  margin-bottom: 0.25rem;
}
.burbuja small {
  display: block;
  font-size: 0.72rem;
  opacity: 0.75;
  margin-top: 0.15rem;
}
.escribir {
  display: flex;
  gap: 0.5rem;
  align-items: flex-end;
  margin-top: 0.75rem;
}
.escribir textarea {
  flex: 1;
  font: inherit;
  resize: vertical;
  min-height: 2.4rem;
  max-height: 8rem;
  padding: 0.5rem 0.6rem;
  border: 1px solid var(--borde);
  border-radius: var(--radio-control);
  background: var(--superficie);
  color: var(--texto);
}
.foto {
  font-size: 1.3rem;
  background: none;
  border: 1px solid var(--borde);
  border-radius: var(--radio-control);
  padding: 0.3rem 0.5rem;
  cursor: pointer;
}
</style>
