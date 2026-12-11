<script setup lang="ts">
const props = defineProps<{ ruta: string; min: number | null | undefined; max: number | null | undefined; editable: boolean }>()
const emit = defineEmits<{ guardado: [] }>()
const api = useApi()
const abierto = ref(false)
const d = reactive({ min: props.min != null ? String(props.min).replace('.', ',') : '', max: props.max != null ? String(props.max).replace('.', ',') : '' })
const error = ref('')
const num = (x: string) => (x.trim() ? Number(x.trim().replace(',', '.')) : null)

async function guardar() {
  error.value = ''
  try {
    await api.put(props.ruta, { peso_min: num(d.min), peso_max: num(d.max) })
    abierto.value = false
    emit('guardado')
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo guardar'
  }
}
const texto = computed(() => {
  if (props.min == null && props.max == null) return 'Sin rango de peso'
  const f = (v: number) => String(v).replace('.', ',')
  if (props.min != null && props.max != null) return `Rango esperado: ${f(props.min)} a ${f(props.max)} kg`
  return props.min != null ? `Mínimo esperado: ${f(props.min)} kg` : `Máximo esperado: ${f(props.max!)} kg`
})
</script>

<template>
  <div class="rango">
    <template v-if="!abierto">
      <span>{{ texto }}</span>
      <button v-if="editable" class="enlace" type="button" @click="abierto = true">{{ min == null && max == null ? 'definir' : 'cambiar' }}</button>
    </template>
    <form v-else class="formulario" @submit.prevent="guardar">
      <div class="fila">
        <label class="campo">
          Mínimo (kg)
          <input v-model="d.min" inputmode="decimal" pattern="\d{1,3}([.,]\d{1,2})?" />
        </label>
        <label class="campo">
          Máximo (kg)
          <input v-model="d.max" inputmode="decimal" pattern="\d{1,3}([.,]\d{1,2})?" />
        </label>
      </div>
      <small class="nota">Si un peso nuevo queda afuera, les llega un aviso por email a los tutores. Dejalo vacío para no usar ese límite.</small>
      <p v-if="error" class="mensaje error">{{ error }}</p>
      <div class="acciones">
        <button class="boton">Guardar</button>
        <button class="enlace" type="button" @click="abierto = false">Cancelar</button>
      </div>
    </form>
  </div>
</template>

<style scoped>
.rango {
  font-size: 0.9rem;
  color: var(--texto-suave);
  display: flex;
  gap: 0.5rem;
  align-items: center;
  flex-wrap: wrap;
}
.rango form {
  flex-basis: 100%;
}
.acciones {
  display: flex;
  gap: 1rem;
  align-items: center;
}
.nota {
  color: var(--texto-suave);
}
</style>
