<script setup lang="ts">
definePageMeta({ middleware: ['auth', 'admin'] })
useHead({ title: 'Reseñas reportadas · Vete' })

interface Reportada {
  id: string
  puntaje: number
  comentario: string | null
  respuesta: string | null
  reporte_motivo: string | null
  creado_en: string
  negocio: { id: string; nombre: string } | null
  usuario: { nombre: string | null; email: string | null } | null
}
const api = useApi()
const lista = ref<Reportada[] | null>(null)
const error = ref('')

async function cargar() {
  try {
    lista.value = await api.get<Reportada[]>('/admin/resenas')
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
  }
}

async function moderar(r: Reportada, oculta: boolean) {
  try {
    await api.post(`/admin/resenas/${r.id}`, { oculta })
    await cargar()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo guardar'
  }
}
onMounted(cargar)
</script>

<template>
  <main class="pagina">
    <NuxtLink to="/inicio" class="volver">← Mi cuenta</NuxtLink>
    <h1>Reseñas reportadas</h1>
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-if="!lista" class="mensaje">Cargando…</p>
    <p v-else-if="!lista.length" class="mensaje">No hay reseñas para revisar.</p>
    <article v-for="r in lista" :key="r.id" class="tarjeta formulario">
      <header>
        <Estrellas :valor="r.puntaje" />
        <small>{{ r.negocio?.nombre }} · {{ r.usuario?.nombre || r.usuario?.email }} · {{ fechaCorta(r.creado_en) }}</small>
      </header>
      <p v-if="r.comentario">{{ r.comentario }}</p>
      <p class="motivo"><b>Motivo del reporte:</b> {{ r.reporte_motivo }}</p>
      <div class="acciones">
        <button class="boton" type="button" @click="moderar(r, true)">Ocultar</button>
        <button class="boton secundario" type="button" @click="moderar(r, false)">Mantener publicada</button>
      </div>
    </article>
  </main>
</template>

<style scoped>
.volver {
  color: var(--accion);
  font-size: 0.9rem;
}
header {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
}
header small,
.motivo {
  color: var(--texto-suave);
}
p {
  margin: 0;
}
.acciones {
  display: flex;
  gap: 0.75rem;
}
</style>
