<script setup lang="ts">
definePageMeta({ middleware: ['auth', 'admin'] })
useHead({ title: 'Panel · Admin · Vete' })

const api = useApi()
const pendientes = ref<{ negocios: number | null; resenas: number | null; lugares: number | null }>({ negocios: null, resenas: null, lugares: null })

async function contar(ruta: string) {
  try {
    return (await api.get<unknown[]>(ruta)).length
  } catch {
    return null
  }
}

onMounted(async () => {
  const [negocios, resenas, lugares] = await Promise.all([
    contar('/admin/prestadores?estado=pendiente'),
    contar('/admin/resenas'),
    contar('/admin/lugares?estado=pendiente'),
  ])
  pendientes.value = { negocios, resenas, lugares }
})

const SECCIONES = computed(() => [
  { a: '/admin/prestadores', icono: 'building-store', titulo: 'Negocios', texto: 'Aprobar, rechazar o suspender altas.', n: pendientes.value.negocios, que: 'por revisar' },
  { a: '/admin/resenas', icono: 'flag', titulo: 'Reseñas reportadas', texto: 'Mantener u ocultar reseñas denunciadas.', n: pendientes.value.resenas, que: 'reportadas' },
  { a: '/admin/lugares', icono: 'trees', titulo: 'Lugares pet friendly', texto: 'Revisar propuestas, editar y publicar.', n: pendientes.value.lugares, que: 'propuestos' },
  { a: '/admin/contenidos', icono: 'book', titulo: 'Contenidos de Vete', texto: 'Consejos, noticias y programas; ocultar los de negocios.', n: null, que: '' },
])
</script>

<template>
  <main class="pagina panel">
    <h1>Panel de administración</h1>
    <p class="mensaje">Lo que está esperando una revisión. Desde acá no se ven historias clínicas ni conversaciones privadas.</p>
    <NuxtLink v-for="s in SECCIONES" :key="s.a" :to="s.a" class="tarjeta seccion">
      <span class="icono"><Icono :nombre="s.icono" tam="24" /></span>
      <span class="texto">
        <strong>{{ s.titulo }}</strong>
        <small>{{ s.texto }}</small>
      </span>
      <span v-if="s.n" class="etiqueta" data-estado="pendiente">{{ s.n }} {{ s.que }}</span>
    </NuxtLink>
  </main>
</template>

<style scoped>
.panel {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 0.75rem;
}
.panel h1,
.panel .mensaje {
  margin: 0;
}
.seccion {
  display: flex;
  align-items: center;
  gap: 0.85rem;
  color: inherit;
  text-decoration: none;
}
.icono {
  display: grid;
  place-items: center;
  width: 46px;
  height: 46px;
  flex-shrink: 0;
  border-radius: var(--radio-icono);
  background: var(--acento-suave);
}
.texto {
  display: grid;
  gap: 0.15rem;
  flex: 1;
  min-width: 0;
}
.texto small {
  color: var(--texto-suave);
}
</style>
