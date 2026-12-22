<script setup lang="ts">
definePageMeta({ middleware: ['auth', 'admin'] })
useHead({ title: 'Datos de prueba · Admin · Vete' })

interface Grupo {
  tabla: string
  titulo: string
  sql: string
  items: string[]
}
const api = useApi()
const grupos = ref<Grupo[] | null>(null)
const error = ref('')
const total = computed(() => (grupos.value ?? []).reduce((s, g) => s + g.items.length, 0))

onMounted(async () => {
  try {
    grupos.value = await api.get<Grupo[]>('/admin/datos-prueba')
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
  }
})
</script>

<template>
  <main class="pagina prueba">
    <h1>Datos de prueba</h1>
    <p class="suave">
      Todo lo que está marcado como ficticio. Antes del lanzamiento se borra corriendo en Supabase el SQL que figura en cada grupo.
      Desde la app no se borra nada, para evitar accidentes.
    </p>
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-else-if="!grupos" class="mensaje">Cargando…</p>
    <template v-else>
      <p v-if="!total" class="tarjeta">No quedan datos de prueba.</p>
      <section v-for="g in grupos" :key="g.tabla" class="tarjeta grupo">
        <header>
          <strong>{{ g.titulo }}</strong>
          <span class="etiqueta" :data-estado="g.items.length ? 'pendiente' : 'aprobado'">{{ g.items.length || 'Ninguno' }}</span>
        </header>
        <ul v-if="g.items.length">
          <li v-for="(n, i) in g.items" :key="i">{{ n }}</li>
        </ul>
        <small v-if="g.items.length" class="suave">Para borrarlos: <code>{{ g.sql }}</code></small>
      </section>
      <p class="suave">Además, antes del lanzamiento un veterinario tiene que revisar primeros auxilios, los contenidos de Vete y las indicaciones del asistente.</p>
    </template>
  </main>
</template>

<style scoped>
.prueba {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 0.75rem;
}
.prueba h1,
.suave {
  margin: 0;
}
.suave {
  color: var(--texto-suave);
}
.grupo {
  display: grid;
  gap: 0.4rem;
}
.grupo header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.75rem;
}
.grupo ul {
  margin: 0;
  padding-left: 1.2rem;
}
code {
  overflow-wrap: anywhere;
}
</style>
