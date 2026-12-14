<script setup lang="ts">
interface Perfil {
  especies_aceptadas: string[]
  tamanos_aceptados: string[]
  a_domicilio: boolean
  zona_km: number | null
}
const props = defineProps<{ prestadorId: string; inicial: Perfil }>()
const emit = defineEmits<{ guardado: [p: Perfil] }>()
const api = useApi()
const f = reactive({
  especies: [...(props.inicial.especies_aceptadas ?? [])],
  tamanos: [...(props.inicial.tamanos_aceptados ?? [])],
  a_domicilio: props.inicial.a_domicilio,
  zona_km: props.inicial.zona_km === null ? '' : String(props.inicial.zona_km).replace('.', ','),
})
const guardando = ref(false)
const aviso = ref('')

async function guardar() {
  aviso.value = ''
  const zona = leerNumero(f.zona_km)
  if (f.a_domicilio && (!zona || Number.isNaN(zona))) {
    aviso.value = 'Indicá hasta cuántos km vas a domicilio'
    return
  }
  guardando.value = true
  try {
    const p = await api.put<Perfil>(`/prestadores/${props.prestadorId}/cuidador-config`, {
      especies_aceptadas: f.especies,
      tamanos_aceptados: f.tamanos,
      a_domicilio: f.a_domicilio,
      zona_km: f.a_domicilio ? zona : null,
    })
    emit('guardado', p)
    aviso.value = 'Guardado'
  } catch (e) {
    aviso.value = e instanceof Error ? e.message : 'No se pudo guardar'
  } finally {
    guardando.value = false
  }
}
</script>

<template>
  <form class="tarjeta formulario" @submit.prevent="guardar">
    <fieldset>
      <legend>Qué mascotas recibís</legend>
      <label v-for="(t, k) in ESPECIES" :key="k" class="check">
        <input v-model="f.especies" type="checkbox" :value="k" />
        {{ t }}
      </label>
      <small class="nota">Si no marcás ninguna, se entiende que recibís todas.</small>
    </fieldset>
    <fieldset>
      <legend>Tamaños</legend>
      <label v-for="(t, k) in TAMANOS" :key="k" class="check">
        <input v-model="f.tamanos" type="checkbox" :value="k" />
        {{ t }}
      </label>
    </fieldset>
    <label class="check">
      <input v-model="f.a_domicilio" type="checkbox" />
      Voy a domicilio (paseos o visitas)
    </label>
    <label v-if="f.a_domicilio" class="campo">
      Hasta cuántos km desde mi dirección
      <input v-model="f.zona_km" inputmode="decimal" placeholder="Ej.: 5" />
    </label>
    <p v-if="aviso" class="mensaje">{{ aviso }}</p>
    <button class="boton" :disabled="guardando">{{ guardando ? 'Guardando…' : 'Guardar' }}</button>
  </form>
</template>

<style scoped>
fieldset {
  border: 1px solid var(--borde);
  border-radius: var(--radio-control);
  padding: 0.5rem 0.75rem;
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem 1rem;
}
.check {
  display: flex;
  gap: 0.4rem;
  align-items: center;
}
.nota {
  width: 100%;
  color: var(--texto-suave);
}
</style>
