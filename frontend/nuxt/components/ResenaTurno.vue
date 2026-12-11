<script setup lang="ts">
interface MiResena {
  id: string
  turno_id: string
  puntaje: number
  comentario: string | null
  respuesta: string | null
}
const props = defineProps<{ turnoId: string; resena?: MiResena | null }>()
const emit = defineEmits<{ guardada: [] }>()
const api = useApi()
const abierto = ref(false)
const puntaje = ref(props.resena?.puntaje ?? 0)
const comentario = ref(props.resena?.comentario ?? '')
const error = ref('')
const guardando = ref(false)

async function guardar() {
  if (!puntaje.value) {
    error.value = 'Elegí de 1 a 5 estrellas'
    return
  }
  guardando.value = true
  error.value = ''
  try {
    await api.post(`/mis-turnos/${props.turnoId}/resena`, { puntaje: puntaje.value, comentario: comentario.value.trim() || null })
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
  <div class="resena">
    <template v-if="!abierto">
      <template v-if="resena">
        <span><Estrellas :valor="resena.puntaje" /> Tu opinión</span>
        <button class="enlace" type="button" @click="abierto = true">editar</button>
        <p v-if="resena.respuesta" class="respuesta">Respuesta del negocio: {{ resena.respuesta }}</p>
      </template>
      <button v-else class="enlace" type="button" @click="abierto = true">★ Contá cómo te fue</button>
    </template>
    <form v-else class="formulario" @submit.prevent="guardar">
      <Estrellas v-model:valor="puntaje" editable />
      <label class="campo">
        Comentario (opcional, se publica con tu nombre y la inicial del apellido)
        <textarea v-model="comentario" rows="3" maxlength="1000" />
      </label>
      <p v-if="error" class="mensaje error">{{ error }}</p>
      <div class="acciones">
        <button class="boton" :disabled="guardando">{{ guardando ? 'Guardando…' : 'Publicar' }}</button>
        <button class="enlace" type="button" @click="abierto = false">Cancelar</button>
      </div>
    </form>
  </div>
</template>

<style scoped>
.resena {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  align-items: center;
  font-size: 0.9rem;
}
.resena form {
  flex-basis: 100%;
}
.respuesta {
  flex-basis: 100%;
  margin: 0;
  color: var(--texto-suave);
  font-style: italic;
}
.acciones {
  display: flex;
  gap: 1rem;
  align-items: center;
}
</style>
