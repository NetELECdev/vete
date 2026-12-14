<script setup lang="ts">
const props = defineProps<{ mascotaId: string; nombreMascota: string; soyTitular: boolean }>()
const emit = defineEmits<{ cambio: [] }>()

interface Estado {
  fallecida_en: string | null
  memorial: { mensaje: string | null; publico: boolean; velas: number; creado_en: string } | null
}
const api = useApi()
const estado = ref<Estado | null>(null)
const f = reactive({ fallecida_en: fechaLocal(new Date()), mensaje: '', publico: false })
const guardando = ref(false)
const error = ref('')
const confirmar = ref(false)
const deshacer = ref(false)

function aplicar(e: Estado) {
  estado.value = e
  if (e.fallecida_en) f.fallecida_en = e.fallecida_en
  f.mensaje = e.memorial?.mensaje ?? ''
  f.publico = e.memorial?.publico ?? false
}

async function guardar() {
  guardando.value = true
  error.value = ''
  try {
    const eraNueva = !estado.value?.fallecida_en
    aplicar(await api.put(`/mis-mascotas/${props.mascotaId}/memorial`, { fallecida_en: f.fallecida_en, mensaje: f.mensaje || null, publico: f.publico }))
    confirmar.value = false
    if (eraNueva) emit('cambio')
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo guardar'
  } finally {
    guardando.value = false
  }
}

async function quitar() {
  try {
    aplicar(await api.pedir(`/mis-mascotas/${props.mascotaId}/memorial`, { method: 'DELETE' }))
    deshacer.value = false
    emit('cambio')
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo deshacer'
  }
}

onMounted(async () => {
  try {
    aplicar(await api.get<Estado>(`/mis-mascotas/${props.mascotaId}/memorial`))
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
  }
})
</script>

<template>
  <section class="formulario">
    <p v-if="!estado && !error" class="mensaje">Cargando…</p>

    <template v-if="estado?.fallecida_en">
      <div class="tarjeta recuerdo">
        <span class="vela"><Icono nombre="candle" tam="40" :grosor="1.5" /></span>
        <strong>En memoria de {{ nombreMascota }}</strong>
        <small>Nos dejó el {{ fechaCorta(estado.fallecida_en) }}</small>
        <p v-if="estado.memorial?.mensaje">{{ estado.memorial.mensaje }}</p>
        <small v-if="estado.memorial?.publico">Está en el <NuxtLink to="/memorial">Memorial de Vete</NuxtLink> · {{ estado.memorial.velas }} vela{{ estado.memorial.velas === 1 ? '' : 's' }} encendida{{ estado.memorial.velas === 1 ? '' : 's' }}</small>
      </div>
    </template>
    <p v-else-if="estado" class="mensaje suave">
      Si {{ nombreMascota }} falleció, podés dejarlo registrado acá. Se apagan sus recordatorios, la chapita QR y los avisos de vacunas, y su historia queda guardada.
    </p>

    <form v-if="estado && soyTitular && (estado.fallecida_en || confirmar)" class="tarjeta formulario" @submit.prevent="guardar">
      <label class="campo">
        Fecha
        <input v-model="f.fallecida_en" type="date" :max="fechaLocal(new Date())" required />
      </label>
      <label class="campo">
        Unas palabras (opcional)
        <textarea v-model="f.mensaje" rows="3" maxlength="1000" :placeholder="`Lo que quieras recordar de ${nombreMascota}`" />
      </label>
      <label class="check">
        <input v-model="f.publico" type="checkbox" />
        Mostrarlo en el Memorial de Vete, con su foto, para que otras personas puedan encenderle una vela
      </label>
      <p v-if="error" class="mensaje error">{{ error }}</p>
      <div class="botones">
        <button class="boton" type="submit" :disabled="guardando">{{ guardando ? 'Guardando…' : 'Guardar' }}</button>
        <button v-if="!estado.fallecida_en" class="enlace" type="button" @click="confirmar = false">Cancelar</button>
      </div>
    </form>
    <button v-else-if="estado && soyTitular && !estado.fallecida_en" class="boton secundario" type="button" @click="confirmar = true">
      Registrar que falleció
    </button>

    <div v-if="estado?.fallecida_en && soyTitular" class="deshacer">
      <button v-if="!deshacer" class="enlace" type="button" @click="deshacer = true">Lo marqué por error</button>
      <template v-else>
        <span>Vuelve a figurar en Mis mascotas. Los recordatorios que se apagaron hay que volver a activarlos.</span>
        <button class="boton secundario" type="button" @click="quitar">Deshacer</button>
        <button class="enlace" type="button" @click="deshacer = false">No</button>
      </template>
    </div>
    <p v-if="error && !(estado && soyTitular)" class="mensaje error">{{ error }}</p>
  </section>
</template>

<style scoped>
.suave {
  color: var(--texto-suave);
}
.recuerdo {
  display: grid;
  justify-items: center;
  gap: 0.3rem;
  text-align: center;
}
.recuerdo .vela {
  font-size: 2.5rem;
}
.recuerdo p {
  white-space: pre-line;
  font-style: italic;
  margin: 0.4rem 0;
}
.recuerdo small {
  color: var(--texto-suave);
}
.recuerdo a {
  color: var(--accion);
}
.check {
  display: flex;
  gap: 0.5rem;
  align-items: flex-start;
  font-size: 0.9rem;
}
.botones,
.deshacer {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
  align-items: center;
  font-size: 0.9rem;
}
</style>
