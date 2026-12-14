<script setup lang="ts">
const props = defineProps<{ prestadorId: string; tipo: 'turno' | 'estadia'; refId: string }>()
const emit = defineEmits<{ guardada: [] }>()

interface Estado {
  se_puede: boolean
  motivo: string | null
  tutor: string | null
  calificacion: { puntaje: number; comentario: string | null } | null
}
const api = useApi()
const abierto = ref(false)
const info = ref<Estado | null>(null)
const puntaje = ref(0)
const comentario = ref('')
const guardando = ref(false)
const error = ref('')
const ruta = computed(() => `/prestadores/${props.prestadorId}/calificaciones/${props.tipo}/${props.refId}`)

async function abrir() {
  abierto.value = !abierto.value
  if (!abierto.value || info.value) return
  error.value = ''
  try {
    info.value = await api.get<Estado>(ruta.value)
    puntaje.value = info.value.calificacion?.puntaje ?? 0
    comentario.value = info.value.calificacion?.comentario ?? ''
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
  }
}

async function guardar() {
  if (!puntaje.value) {
    error.value = 'Elegí de 1 a 5 estrellas'
    return
  }
  guardando.value = true
  error.value = ''
  try {
    const c = await api.put<{ puntaje: number; comentario: string | null }>(ruta.value, {
      puntaje: puntaje.value,
      comentario: comentario.value.trim() || null,
    })
    if (info.value) info.value.calificacion = c
    abierto.value = false
    emit('guardada')
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo guardar'
  } finally {
    guardando.value = false
  }
}
</script>

<template>
  <span class="calificar">
    <button class="enlace" type="button" @click="abrir">
      <template v-if="info?.calificacion">Tutor: {{ '★'.repeat(info.calificacion.puntaje) }}</template>
      <template v-else>Calificar tutor</template>
    </button>
    <span v-if="abierto" class="tarjeta caja">
      <p v-if="error" class="mensaje error">{{ error }}</p>
      <p v-if="!info && !error" class="mensaje">Cargando…</p>
      <template v-else-if="info">
        <small v-if="info.tutor">¿Cómo fue con {{ info.tutor }}? Puntualidad, trato y cuidado de su mascota.</small>
        <template v-if="info.se_puede">
          <Estrellas v-model:valor="puntaje" editable tamano="1.4rem" />
          <input v-model="comentario" maxlength="300" placeholder="Comentario (opcional). Lo ve el tutor y los refugios a los que les pida adoptar" />
          <span class="fila">
            <button class="boton" type="button" :disabled="guardando" @click="guardar">{{ guardando ? 'Guardando…' : 'Guardar' }}</button>
            <button class="enlace" type="button" @click="abierto = false">Cerrar</button>
          </span>
        </template>
        <small v-else>{{ info.motivo }}</small>
      </template>
    </span>
  </span>
</template>

<style scoped>
.calificar {
  display: contents;
}
.caja {
  display: grid;
  gap: 0.4rem;
  flex-basis: 100%;
  width: 100%;
}
.caja small {
  color: var(--texto-suave);
}
.caja input {
  padding: 0.4rem 0.6rem;
  border: 1px solid var(--borde);
  border-radius: var(--radio-control);
  font: inherit;
}
</style>
