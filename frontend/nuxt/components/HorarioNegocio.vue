<script setup lang="ts">
const props = withDefaults(defineProps<{
  prestadorId: string
  conTurnos?: boolean
  inicial: { horario?: Record<string, string[][]>; turnos_online?: boolean; anticipacion_horas?: number; dias_maximos?: number }
}>(), { conTurnos: true })
const emit = defineEmits<{ guardado: [negocio: any] }>()
const api = useApi()

const DIAS: [string, string][] = [
  ['lun', 'Lunes'],
  ['mar', 'Martes'],
  ['mie', 'Miércoles'],
  ['jue', 'Jueves'],
  ['vie', 'Viernes'],
  ['sab', 'Sábado'],
  ['dom', 'Domingo'],
]

const dias = reactive(
  Object.fromEntries(
    DIAS.map(([k]) => {
      const f = props.inicial.horario?.[k] ?? []
      return [k, { abierto: f.length > 0, franjas: f.length ? f.map(([a, b]) => ({ a, b })) : [{ a: '09:00', b: '13:00' }] }]
    }),
  ) as Record<string, { abierto: boolean; franjas: { a: string; b: string }[] }>,
)
const online = ref(props.inicial.turnos_online ?? false)
const anticipacion = ref(props.inicial.anticipacion_horas ?? 2)
const diasMaximos = ref(props.inicial.dias_maximos ?? 30)
const guardando = ref(false)
const aviso = ref('')
const error = ref('')

function copiarLunes() {
  for (const [k] of DIAS.slice(1, 5)) {
    dias[k].abierto = dias.lun.abierto
    dias[k].franjas = dias.lun.franjas.map((f) => ({ ...f }))
  }
}

async function guardar() {
  guardando.value = true
  aviso.value = ''
  error.value = ''
  const horario = Object.fromEntries(
    DIAS.filter(([k]) => dias[k].abierto).map(([k]) => [k, dias[k].franjas.map((f) => [f.a, f.b])]),
  )
  try {
    const r = await api.put(`/prestadores/${props.prestadorId}/agenda-config`, {
      horario,
      turnos_online: online.value,
      anticipacion_horas: Number(anticipacion.value),
      dias_maximos: Number(diasMaximos.value),
    })
    aviso.value = 'Horario guardado'
    emit('guardado', r)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo guardar'
  } finally {
    guardando.value = false
  }
}
</script>

<template>
  <form class="tarjeta formulario" @submit.prevent="guardar">
    <h3>{{ !conTurnos ? 'Horario de atención' : 'Horario de atención y turnos online' }}</h3>
    <div v-for="[k, nombre] in DIAS" :key="k" class="dia">
      <label class="nombre">
        <input v-model="dias[k].abierto" type="checkbox" />
        {{ nombre }}
      </label>
      <div v-if="dias[k].abierto" class="franjas">
        <div v-for="(f, i) in dias[k].franjas" :key="i" class="franja">
          <input v-model="f.a" type="time" step="900" required aria-label="Desde" />
          <span>a</span>
          <input v-model="f.b" type="time" step="900" required aria-label="Hasta" />
          <button v-if="dias[k].franjas.length > 1" class="enlace" type="button" @click="dias[k].franjas.splice(i, 1)">quitar</button>
        </div>
        <button v-if="dias[k].franjas.length < 3" class="enlace" type="button" @click="dias[k].franjas.push({ a: '16:00', b: '20:00' })">
          + otra franja
        </button>
      </div>
      <span v-else class="cerrado">Cerrado</span>
    </div>
    <button class="enlace" type="button" @click="copiarLunes">Copiar el lunes a martes–viernes</button>

    <label v-if="conTurnos" class="online">
      <input v-model="online" type="checkbox" />
      Aceptar turnos online desde la ficha pública
    </label>
    <div v-if="online && conTurnos" class="fila">
      <label class="campo">
        Anticipación mínima (horas)
        <input v-model.number="anticipacion" type="number" min="0" max="168" />
      </label>
      <label class="campo">
        Hasta cuántos días adelante
        <input v-model.number="diasMaximos" type="number" min="1" max="90" />
      </label>
    </div>
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-if="aviso" class="mensaje ok">{{ aviso }}</p>
    <button class="boton" :disabled="guardando">{{ guardando ? 'Guardando…' : 'Guardar horario' }}</button>
  </form>
</template>

<style scoped>
h3 {
  margin: 0;
  font-size: 1rem;
  color: var(--accion);
}
.dia {
  display: grid;
  grid-template-columns: 8rem 1fr;
  gap: 0.5rem;
  align-items: start;
  padding: 0.35rem 0;
  border-bottom: 1px solid var(--borde);
}
.nombre,
.online {
  display: flex;
  gap: 0.4rem;
  align-items: center;
}
.franjas {
  display: grid;
  gap: 0.3rem;
  justify-items: start;
}
.franja {
  display: flex;
  gap: 0.4rem;
  align-items: center;
}
.franja input {
  font: inherit;
  padding: 0.25rem 0.35rem;
  border: 1px solid var(--borde);
  border-radius: 6px;
  background: var(--bg);
  color: var(--texto);
}
.cerrado {
  color: var(--texto-suave);
  font-size: 0.9rem;
}
.online {
  margin-top: 0.5rem;
  font-weight: 600;
}
</style>
