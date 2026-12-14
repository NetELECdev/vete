<script setup lang="ts">
const props = defineProps<{ mascotaId: string; atencionId: string; nota: string | null; pagado: Record<string, number> | null }>()
const emit = defineEmits<{ cambio: [] }>()
const api = useApi()
const editandoNota = ref(false)
const texto = ref(props.nota ?? '')
const pagando = ref(false)
const monto = ref('')
const error = ref('')

const dinero = (n: number, moneda: string) =>
  new Intl.NumberFormat('es-AR', { style: 'currency', currency: moneda, maximumFractionDigits: 0 }).format(n)

async function guardarNota() {
  error.value = ''
  try {
    await api.put(`/mis-mascotas/${props.mascotaId}/atenciones/${props.atencionId}/nota`, { nota: texto.value.trim() || null })
    editandoNota.value = false
    emit('cambio')
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo guardar'
  }
}

async function guardarPago() {
  const n = Number(monto.value.replace(/\./g, '').replace(',', '.'))
  if (!(n > 0)) {
    error.value = 'Revisá el monto'
    return
  }
  error.value = ''
  try {
    await api.post(`/mis-mascotas/${props.mascotaId}/gastos`, { categoria: 'veterinaria', monto: n, moneda: 'ARS', atencion_id: props.atencionId, descripcion: 'Consulta' })
    pagando.value = false
    monto.value = ''
    emit('cambio')
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo guardar'
  }
}
</script>

<template>
  <div class="visita">
    <p v-if="nota && !editandoNota" class="nota"><b>Mis notas:</b> {{ nota }}</p>
    <form v-if="editandoNota" class="formulario" @submit.prevent="guardarNota">
      <textarea v-model="texto" rows="3" maxlength="2000" aria-label="Mis notas" placeholder="Lo que te dijeron, dudas para la próxima, cómo siguió…" />
      <div class="acciones">
        <button class="boton">Guardar</button>
        <button class="enlace" type="button" @click="editandoNota = false">Cancelar</button>
      </div>
    </form>
    <p v-if="pagado" class="pagado">
      Pagaste {{ Object.entries(pagado).map(([m, v]) => dinero(v, m)).join(' y ') }}
    </p>
    <form v-if="pagando" class="pago" @submit.prevent="guardarPago">
      <input v-model="monto" inputmode="decimal" required placeholder="Monto en $" aria-label="Monto pagado" />
      <button class="boton">Anotar</button>
      <button class="enlace" type="button" @click="pagando = false">Cancelar</button>
    </form>
    <div v-if="!editandoNota && !pagando" class="acciones">
      <button class="enlace" type="button" @click="editandoNota = true">{{ nota ? 'Editar mis notas' : 'Agregar mis notas' }}</button>
      <button class="enlace" type="button" @click="pagando = true">{{ pagado ? 'Anotar otro pago' : 'Anotar lo que pagué' }}</button>
    </div>
    <p v-if="error" class="mensaje error">{{ error }}</p>
  </div>
</template>

<style scoped>
.visita {
  display: grid;
  gap: 0.35rem;
  margin-top: 0.35rem;
  padding-top: 0.5rem;
  border-top: 1px dashed var(--borde);
  font-size: 0.9rem;
}
.visita p {
  margin: 0;
}
.nota {
  white-space: pre-line;
}
.pagado {
  color: var(--texto-suave);
}
.acciones,
.pago {
  display: flex;
  gap: 0.75rem;
  align-items: center;
  flex-wrap: wrap;
}
textarea,
input {
  font: inherit;
  padding: 0.45rem;
  border: 1px solid var(--borde);
  border-radius: var(--radio-control);
  background: var(--superficie);
  color: var(--texto);
}
.pago input {
  max-width: 10rem;
}
</style>
