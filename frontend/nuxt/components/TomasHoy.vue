<script setup lang="ts">
const props = defineProps<{ tomas: Toma[]; conMascota?: boolean; soloLectura?: boolean }>()
const emit = defineEmits<{ cambio: [] }>()
const api = useApi()
const ocupado = ref('')
const error = ref('')
const ahora = Date.now()

async function marcar(t: Toma, omitido = false) {
  ocupado.value = t.cuidado_id + t.programado_para
  error.value = ''
  try {
    await api.post(`/mis-mascotas/${t.mascota_id}/cuidados/${t.cuidado_id}/registros`, { programado_para: t.programado_para, omitido })
    emit('cambio')
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo registrar'
  } finally {
    ocupado.value = ''
  }
}

async function deshacer(t: Toma) {
  if (!t.registro) return
  ocupado.value = t.cuidado_id + t.programado_para
  try {
    await api.pedir(`/mis-mascotas/${t.mascota_id}/cuidados/${t.cuidado_id}/registros/${t.registro.id}`, { method: 'DELETE' })
    emit('cambio')
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo deshacer'
  } finally {
    ocupado.value = ''
  }
}
const atrasada = (t: Toma) => !t.registro && new Date(t.programado_para).getTime() < ahora - 30 * 60 * 1000
</script>

<template>
  <div class="tomas">
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <div v-for="t in props.tomas" :key="t.cuidado_id + t.programado_para" class="toma" :data-estado="t.registro ? (t.registro.omitido ? 'omitida' : 'hecha') : atrasada(t) ? 'atrasada' : 'pendiente'">
      <span class="hora">{{ t.hora }}</span>
      <span class="que">
        <Icono :nombre="ICONO_CUIDADO[t.tipo]" /> <strong>{{ t.nombre }}</strong>{{ t.detalle ? ` · ${t.detalle}` : '' }}
        <small v-if="conMascota && t.mascota">{{ t.mascota }}</small>
      </span>
      <template v-if="t.registro">
        <span class="estado">{{ t.registro.omitido ? 'Salteada' : 'Hecha' }}</span>
        <button v-if="!soloLectura" class="enlace" type="button" :disabled="!!ocupado" @click="deshacer(t)">deshacer</button>
      </template>
      <span v-else-if="soloLectura" class="estado">{{ atrasada(t) ? 'Sin registrar' : 'Pendiente' }}</span>
      <template v-else>
        <button class="boton chico" type="button" :disabled="!!ocupado" @click="marcar(t)">Hecho</button>
        <button class="enlace" type="button" :disabled="!!ocupado" @click="marcar(t, true)">saltear</button>
      </template>
    </div>
  </div>
</template>

<style scoped>
.tomas {
  display: grid;
  gap: 0.4rem;
}
.toma {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  padding: 0.5rem 0.75rem;
  border-radius: var(--radio-control);
  background: var(--superficie);
  border: 1px solid var(--borde);
}
.toma[data-estado='hecha'] {
  background: var(--chip-ok-bg);
  color: var(--chip-ok-texto);
}
.toma[data-estado='omitida'] {
  opacity: 0.7;
}
.toma[data-estado='atrasada'] {
  border-left: 4px solid var(--destacado);
}
.hora {
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}
.que {
  flex: 1;
  min-width: 0;
}
.que small {
  display: block;
  color: var(--texto-suave);
}
.estado {
  font-size: 0.85rem;
  font-weight: 600;
}
.boton.chico {
  padding: 0.3rem 0.75rem;
  font-size: 0.85rem;
}
</style>
