<script setup lang="ts">
definePageMeta({ layout: false })

const { pedir } = useApi()
const estado = ref<'esperando' | 'ok' | 'error'>('esperando')
const detalle = ref('')

onMounted(async () => {
  try {
    const r = await pedir<{ estado: string; version: string }>('/salud')
    estado.value = 'ok'
    detalle.value = `API ${r.version}`
  } catch (e) {
    estado.value = 'error'
    detalle.value = e instanceof Error ? e.message : 'Sin respuesta'
  }
})
</script>

<template>
  <main class="intro">
    <img src="/icono.svg" alt="" width="72" height="72" />
    <h1>Vete</h1>
    <p class="bajada">Agenda, historia clínica y vacunas para tu veterinaria.</p>
    <p class="estado" :data-estado="estado">
      <template v-if="estado === 'esperando'">Despertando el servidor…</template>
      <template v-else-if="estado === 'ok'">Conectado · {{ detalle }}</template>
      <template v-else>No se pudo conectar con la API ({{ detalle }})</template>
    </p>
    <NuxtLink class="boton" to="/explorar">Explorar veterinarias</NuxtLink>
    <div class="cuenta">
      <NuxtLink class="boton secundario" to="/ingresar">Ingresar</NuxtLink>
      <NuxtLink class="boton secundario" to="/ingresar?modo=registro">Crear cuenta</NuxtLink>
    </div>
  </main>
</template>

<style scoped>
.intro {
  min-height: 100dvh;
  display: grid;
  place-content: center;
  justify-items: center;
  gap: 0.5rem;
  padding: 2rem;
  text-align: center;
}
h1 {
  margin: 0;
  font-size: 2.5rem;
  color: var(--accion);
}
.bajada {
  margin: 0;
  color: var(--texto-suave);
}
.estado {
  margin-top: 1.5rem;
  padding: 0.5rem 1rem;
  border-radius: var(--radio);
  background: var(--superficie);
  border: 1px solid var(--borde);
  font-size: 0.9rem;
}
.boton {
  margin-top: 1rem;
}
.cuenta {
  display: flex;
  gap: 0.5rem;
}
.estado[data-estado='ok'] {
  color: var(--exito);
}
.estado[data-estado='error'] {
  color: var(--peligro);
}
</style>
