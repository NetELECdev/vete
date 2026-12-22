<script setup lang="ts">
definePageMeta({ middleware: ['auth', 'admin'] })
useHead({ title: 'Panel · Admin · Vete' })

interface Resumen {
  usuarios: number
  usuarios_nuevos_30d: number
  mascotas: number
  negocios: { pendiente: number; aprobado: number; rechazado: number; suspendido: number }
  negocios_prueba: number
  turnos_mes: number
  pendientes: { negocios: number; resenas: number; perdidas: number; lugares: number }
}

const api = useApi()
const r = ref<Resumen | null>(null)
const error = ref('')

onMounted(async () => {
  try {
    r.value = await api.get<Resumen>('/admin/resumen')
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar el panel'
  }
})

const numero = (n: number) => n.toLocaleString('es-AR')
const CIFRAS = computed(() =>
  r.value
    ? [
        { texto: 'Usuarios', n: r.value.usuarios, extra: `${numero(r.value.usuarios_nuevos_30d)} nuevos en 30 días` },
        { texto: 'Mascotas', n: r.value.mascotas, extra: 'sin contar las del memorial' },
        { texto: 'Negocios publicados', n: r.value.negocios.aprobado, extra: `${numero(r.value.negocios_prueba)} de prueba` },
        { texto: 'Turnos del mes', n: r.value.turnos_mes, extra: 'sin cancelados' },
      ]
    : [],
)
const SECCIONES = computed(() => {
  const p = r.value?.pendientes
  return [
    { a: '/admin/prestadores', icono: 'building-store', titulo: 'Negocios', texto: 'Aprobar, rechazar, suspender y marcar de prueba.', n: p?.negocios, que: ['por revisar', 'por revisar'] },
    { a: '/admin/moderacion', icono: 'flag', titulo: 'Reseñas reportadas', texto: 'Mantener u ocultar reseñas denunciadas.', n: p?.resenas, que: ['reportada', 'reportadas'] },
    { a: '/admin/moderacion?ver=perdidas', icono: 'alert-triangle', titulo: 'Avisos de perdidas reportados', texto: 'Ocultar los que no corresponden.', n: p?.perdidas, que: ['reportado', 'reportados'] },
    { a: '/admin/moderacion?ver=memoriales', icono: 'candle', titulo: 'Memoriales y opiniones', texto: 'Revisar lo nuevo de los últimos 30 días.', n: 0, que: ['', ''] },
    { a: '/admin/lugares', icono: 'trees', titulo: 'Lugares pet friendly', texto: 'Revisar propuestas, editar y publicar.', n: p?.lugares, que: ['propuesto', 'propuestos'] },
    { a: '/admin/contenidos', icono: 'book', titulo: 'Contenidos de Vete', texto: 'Consejos, noticias y programas; ocultar los de negocios.', n: 0, que: ['', ''] },
    { a: '/admin/prueba', icono: 'clipboard-list', titulo: 'Datos de prueba', texto: 'Qué hay que borrar antes del lanzamiento.', n: 0, que: ['', ''] },
  ]
})
</script>

<template>
  <main class="pagina panel">
    <h1>Panel de administración</h1>
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-else-if="!r" class="mensaje">Cargando…</p>
    <template v-else>
      <div class="cifras">
        <div v-for="c in CIFRAS" :key="c.texto" class="tarjeta cifra">
          <strong>{{ numero(c.n) }}</strong>
          <span>{{ c.texto }}</span>
          <small>{{ c.extra }}</small>
        </div>
      </div>
      <p v-if="r.negocios.suspendido || r.negocios.rechazado" class="suave">
        También hay {{ r.negocios.suspendido }} {{ r.negocios.suspendido === 1 ? 'negocio suspendido' : 'negocios suspendidos' }} y
        {{ r.negocios.rechazado }} {{ r.negocios.rechazado === 1 ? 'rechazado' : 'rechazados' }}.
      </p>
    </template>

    <h2>Para revisar</h2>
    <NuxtLink v-for="s in SECCIONES" :key="s.a" :to="s.a" class="tarjeta seccion">
      <span class="icono"><Icono :nombre="s.icono" tam="24" /></span>
      <span class="texto">
        <strong>{{ s.titulo }}</strong>
        <small>{{ s.texto }}</small>
      </span>
      <span v-if="s.n" class="etiqueta" data-estado="pendiente">{{ s.n }} {{ s.n === 1 ? s.que[0] : s.que[1] }}</span>
    </NuxtLink>
    <p class="suave">Desde acá no se ven historias clínicas ni conversaciones privadas.</p>
  </main>
</template>

<style scoped>
.panel {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 0.75rem;
}
.panel h1,
.panel h2,
.panel .mensaje {
  margin: 0;
}
.panel h2 {
  margin-top: 0.5rem;
}
.cifras {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
  gap: 0.6rem;
}
.cifra {
  display: grid;
  gap: 0.1rem;
}
.cifra strong {
  font-size: 1.7rem;
  line-height: 1.1;
}
.cifra small,
.suave {
  color: var(--texto-suave);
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
