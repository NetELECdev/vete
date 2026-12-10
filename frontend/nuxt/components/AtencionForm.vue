<script setup lang="ts">
const props = defineProps<{ guardando: boolean; error: string; turnoId?: string | null; motivoInicial?: string | null }>()
const emit = defineEmits<{ guardar: [cuerpo: Record<string, unknown>]; cancelar: [] }>()

const d = reactive({
  tipo: 'consulta',
  motivo: props.motivoInicial ?? '',
  anamnesis: '',
  examen: '',
  diagnostico: '',
  tratamiento: '',
  indicaciones: '',
  proximo_control: '',
  peso_kg: '',
  temperatura: '',
  fecha: fechaLocal(new Date()),
})
const hoy = fechaLocal(new Date())
const errorLocal = ref('')

function numero(x: string) {
  const t = x.trim().replace(',', '.')
  return t === '' ? null : Number(t)
}
const recetas = ref<{ medicamento: string; dosis: string; frecuencia: string; duracion_dias: string | number }[]>([])

function enviar() {
  const v = (x: string) => (x.trim() ? x.trim() : null)
  const peso = numero(d.peso_kg)
  const temp = numero(d.temperatura)
  errorLocal.value = ''
  if (peso !== null && !(peso > 0 && peso < 200)) {
    errorLocal.value = 'Revisá el peso: tiene que estar entre 0 y 200 kg'
    return
  }
  if (temp !== null && !(temp >= 30 && temp <= 45)) {
    errorLocal.value = 'Revisá la temperatura: tiene que estar entre 30 y 45 °C'
    return
  }
  emit('guardar', {
    turno_id: props.turnoId || null,
    fecha: d.fecha === hoy ? null : `${d.fecha}T12:00:00`,
    tipo: d.tipo,
    motivo: v(d.motivo),
    anamnesis: v(d.anamnesis),
    examen: v(d.examen),
    diagnostico: v(d.diagnostico),
    tratamiento: v(d.tratamiento),
    indicaciones: v(d.indicaciones),
    proximo_control: d.proximo_control || null,
    peso_kg: peso,
    temperatura: temp,
    recetas: recetas.value
      .filter((r) => r.medicamento.trim())
      .map((r) => ({
        medicamento: r.medicamento.trim(),
        dosis: v(r.dosis),
        frecuencia: v(r.frecuencia),
        duracion_dias: r.duracion_dias === '' ? null : Number(r.duracion_dias),
      })),
  })
}
</script>

<template>
  <form class="tarjeta formulario" @submit.prevent="enviar">
    <h3>Nueva atención</h3>
    <div class="fila">
      <label class="campo">
        Tipo
        <select v-model="d.tipo">
          <option value="consulta">Consulta</option>
          <option value="control">Control</option>
          <option value="vacunacion">Vacunación</option>
          <option value="estudio">Estudio</option>
          <option value="cirugia">Cirugía</option>
          <option value="urgencia">Urgencia</option>
          <option value="otro">Otro</option>
        </select>
      </label>
      <label class="campo">
        Fecha
        <input v-model="d.fecha" type="date" :max="hoy" required />
      </label>
    </div>
    <label class="campo">
      Motivo
      <input v-model="d.motivo" maxlength="500" />
    </label>
    <div class="fila">
      <label class="campo">
        Peso (kg)
        <input v-model="d.peso_kg" inputmode="decimal" pattern="\d{1,3}([.,]\d{1,2})?" placeholder="12,5" />
      </label>
      <label class="campo">
        Temperatura (°C)
        <input v-model="d.temperatura" inputmode="decimal" pattern="\d{2}([.,]\d)?" placeholder="38,5" />
      </label>
    </div>
    <label class="campo">
      Anamnesis
      <textarea v-model="d.anamnesis" rows="2" maxlength="4000" />
    </label>
    <label class="campo">
      Examen clínico
      <textarea v-model="d.examen" rows="2" maxlength="4000" />
    </label>
    <label class="campo">
      Diagnóstico
      <textarea v-model="d.diagnostico" rows="2" maxlength="2000" />
    </label>
    <label class="campo">
      Tratamiento
      <textarea v-model="d.tratamiento" rows="2" maxlength="2000" />
    </label>
    <label class="campo">
      Indicaciones para el tutor
      <textarea v-model="d.indicaciones" rows="2" maxlength="2000" />
    </label>

    <div class="recetas">
      <strong>Receta</strong>
      <div v-for="(r, i) in recetas" :key="i" class="receta">
        <input v-model="r.medicamento" placeholder="Medicamento" maxlength="120" aria-label="Medicamento" />
        <input v-model="r.dosis" placeholder="Dosis" maxlength="120" aria-label="Dosis" />
        <input v-model="r.frecuencia" placeholder="Cada cuánto" maxlength="120" aria-label="Frecuencia" />
        <input v-model="r.duracion_dias" type="number" min="1" max="365" placeholder="Días" aria-label="Días" />
        <button class="enlace" type="button" @click="recetas.splice(i, 1)">quitar</button>
      </div>
      <button class="enlace" type="button" @click="recetas.push({ medicamento: '', dosis: '', frecuencia: '', duracion_dias: '' })">
        + agregar medicamento
      </button>
    </div>

    <label class="campo">
      Próximo control (opcional)
      <input v-model="d.proximo_control" type="date" />
    </label>
    <p v-if="errorLocal || error" class="mensaje error">{{ errorLocal || error }}</p>
    <div class="acciones">
      <button class="boton" :disabled="guardando">{{ guardando ? 'Guardando…' : 'Guardar atención' }}</button>
      <button class="boton secundario" type="button" @click="emit('cancelar')">Cancelar</button>
    </div>
    <small v-if="turnoId" class="nota">Al guardar, el turno queda como atendido.</small>
  </form>
</template>

<style scoped>
h3 {
  margin: 0;
  color: var(--accion);
  font-size: 1rem;
}
.recetas {
  display: grid;
  gap: 0.4rem;
}
.receta {
  display: grid;
  grid-template-columns: 2fr 1fr 1fr 4rem auto;
  gap: 0.3rem;
  align-items: center;
}
.receta input {
  font: inherit;
  font-size: 0.9rem;
  min-width: 0;
  padding: 0.4rem;
  border: 1px solid var(--borde);
  border-radius: 6px;
  background: var(--bg);
  color: var(--texto);
}
.acciones {
  display: flex;
  gap: 0.5rem;
}
.nota {
  color: var(--texto-suave);
  font-size: 0.8rem;
}
@media (max-width: 520px) {
  .receta {
    grid-template-columns: 1fr 1fr;
  }
}
</style>
