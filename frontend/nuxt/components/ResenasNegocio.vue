<script setup lang="ts">
interface Resena {
  id: string
  puntaje: number
  comentario: string | null
  respuesta: string | null
  reportada: boolean
  oculta: boolean
  creado_en: string
  autor: string
  turno: { inicio: string; mascota: { nombre: string } | null } | null
}
const props = defineProps<{ prestadorId: string; soyTitular: boolean }>()
const api = useApi()
const datos = ref<{ promedio: number | null; cantidad: number; items: Resena[] } | null>(null)
const error = ref('')
const respondiendo = ref('')
const texto = ref('')
const reportando = ref('')
const motivo = ref('')
const base = computed(() => `/prestadores/${props.prestadorId}/resenas`)

async function cargar() {
  try {
    datos.value = await api.get(base.value)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudieron cargar'
  }
}

function abrirRespuesta(r: Resena) {
  respondiendo.value = r.id
  texto.value = r.respuesta ?? ''
}

async function responder(r: Resena) {
  error.value = ''
  try {
    await api.put(`${base.value}/${r.id}/respuesta`, { respuesta: texto.value.trim() || null })
    respondiendo.value = ''
    await cargar()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo guardar'
  }
}

async function reportar(r: Resena) {
  error.value = ''
  try {
    await api.post(`${base.value}/${r.id}/reportar`, { motivo: motivo.value.trim() })
    reportando.value = ''
    motivo.value = ''
    await cargar()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo reportar'
  }
}
onMounted(cargar)
</script>

<template>
  <section class="formulario">
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-if="!datos" class="mensaje">Cargando…</p>
    <template v-else>
      <p v-if="!datos.cantidad" class="mensaje">
        Todavía no hay opiniones. Después de cada atención con turno, Vete le pide al tutor que cuente cómo le fue.
      </p>
      <p v-else class="resumen">
        <strong>{{ String(datos.promedio).replace('.', ',') }}</strong>
        <Estrellas :valor="datos.promedio" />
        <span>{{ datos.cantidad }} {{ datos.cantidad === 1 ? 'opinión' : 'opiniones' }}</span>
      </p>
      <article v-for="r in datos.items" :key="r.id" class="tarjeta opinion" :class="{ oculta: r.oculta }">
        <header>
          <Estrellas :valor="r.puntaje" />
          <small>
            {{ r.autor }}{{ r.turno?.mascota ? ` (${r.turno.mascota.nombre})` : '' }} · {{ fechaCorta(r.creado_en) }}
            <span v-if="r.oculta" class="marca">oculta por moderación</span>
            <span v-else-if="r.reportada" class="marca">en revisión</span>
          </small>
        </header>
        <p v-if="r.comentario">{{ r.comentario }}</p>
        <p v-if="r.respuesta && respondiendo !== r.id" class="respuesta"><b>Tu respuesta:</b> {{ r.respuesta }}</p>
        <form v-if="respondiendo === r.id" class="formulario" @submit.prevent="responder(r)">
          <textarea v-model="texto" rows="3" maxlength="1000" aria-label="Respuesta" placeholder="Respondé con amabilidad: lo leen todos los que visitan tu perfil." />
          <div class="acciones">
            <button class="boton">Publicar respuesta</button>
            <button class="enlace" type="button" @click="respondiendo = ''">Cancelar</button>
          </div>
        </form>
        <form v-else-if="reportando === r.id" class="formulario" @submit.prevent="reportar(r)">
          <input v-model="motivo" required minlength="3" maxlength="300" aria-label="Motivo" placeholder="Por qué la tendríamos que revisar (insultos, datos falsos, no es un cliente…)" />
          <div class="acciones">
            <button class="boton secundario">Enviar a revisión</button>
            <button class="enlace" type="button" @click="reportando = ''">Cancelar</button>
          </div>
        </form>
        <div v-else-if="soyTitular" class="acciones">
          <button class="enlace" type="button" @click="abrirRespuesta(r)">{{ r.respuesta ? 'Editar respuesta' : 'Responder' }}</button>
          <button v-if="!r.reportada && !r.oculta" class="enlace" type="button" @click="reportando = r.id">Reportar</button>
        </div>
      </article>
    </template>
  </section>
</template>

<style scoped>
.resumen {
  display: flex;
  gap: 0.5rem;
  align-items: center;
  margin: 0;
}
.resumen strong {
  font-size: 1.5rem;
}
.resumen span {
  color: var(--texto-suave);
}
.opinion header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  flex-wrap: wrap;
}
.opinion header small {
  color: var(--texto-suave);
}
.opinion p {
  margin: 0.4rem 0 0;
  white-space: pre-line;
}
.oculta {
  opacity: 0.6;
}
.marca {
  margin-left: 0.4rem;
  padding: 0.1rem 0.4rem;
  border-radius: 999px;
  background: var(--chip-pendiente-bg);
  color: var(--chip-pendiente-texto);
  font-size: 0.75rem;
}
.respuesta {
  padding-left: 0.75rem;
  border-left: 3px solid var(--acento-suave);
  color: var(--texto-suave);
  font-size: 0.9rem;
}
textarea,
input {
  font: inherit;
  padding: 0.5rem;
  border: 1px solid var(--borde);
  border-radius: var(--radio-control);
  background: var(--superficie);
  color: var(--texto);
}
.acciones {
  display: flex;
  gap: 1rem;
  align-items: center;
  margin-top: 0.4rem;
}
</style>
