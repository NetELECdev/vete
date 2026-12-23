<script setup lang="ts">
definePageMeta({ middleware: 'auth' })
useHead({ title: 'Sumá tu negocio · Vete' })

const api = useApi()
const route = useRoute()
const tipo = typeof route.query.tipo === 'string' && route.query.tipo in TIPOS_PRESTADOR ? route.query.tipo : 'veterinaria'
const cargando = ref(false)
const error = ref('')

async function guardar(datos: DatosNegocio) {
  error.value = ''
  cargando.value = true
  try {
    const nuevo = await api.post<{ id: string }>('/prestadores', datos)
    await api.cargarYo()
    await navigateTo(`/negocio/${nuevo.id}`, { replace: true })
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo guardar'
  } finally {
    cargando.value = false
  }
}
</script>

<template>
  <main class="pagina">
    <h1>Sumá tu negocio a Vete</h1>
    <p v-if="$route.query.primera === '1'" class="mensaje ok">Listo, ya guardamos a tu mascota. Ahora completá los datos de tu negocio o servicio.</p>
    <p class="mensaje bajada">
      Veterinarias, laboratorios, pet shops, paseadores y todo lo que sea para mascotas. Revisamos cada alta antes de publicarla.
    </p>
    <FormNegocio :inicial="{ tipo }" texto-boton="Enviar para revisión" :cargando="cargando" @guardar="guardar">
      <template #mensajes>
        <p v-if="error" class="mensaje error">{{ error }}</p>
      </template>
      <NuxtLink class="boton secundario" to="/inicio">Cancelar</NuxtLink>
    </FormNegocio>
  </main>
</template>

<style scoped>
.bajada {
  color: var(--texto-suave);
  margin: -0.5rem 0 1rem;
}
</style>
