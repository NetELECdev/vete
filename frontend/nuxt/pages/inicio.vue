<script setup lang="ts">
definePageMeta({ middleware: 'auth' })

const sesion = useSesion()
const api = useApi()
const yo = sesion.yo

onMounted(() => {
  api.cargarYo().catch(() => {})
})

function salir() {
  sesion.cerrar()
  navigateTo('/ingresar', { replace: true })
}

const textoEstado: Record<string, string> = {
  pendiente: 'Esperando aprobación',
  aprobado: 'Aprobada',
  rechazado: 'Rechazada',
  suspendido: 'Suspendida',
}
</script>

<template>
  <main class="pagina">
    <header class="encabezado">
      <h1>Hola{{ yo?.usuario.nombre ? `, ${yo.usuario.nombre}` : '' }}</h1>
      <button class="enlace" type="button" @click="salir">Salir</button>
    </header>

    <section v-if="yo" class="formulario">
      <template v-if="yo.prestadores.length">
        <h2>Tus clínicas</h2>
        <article v-for="p in yo.prestadores" :key="p.id" class="tarjeta clinica">
          <div>
            <strong>{{ p.nombre }}</strong>
            <small>{{ p.rol }}</small>
          </div>
          <span class="etiqueta" :data-estado="p.estado">{{ textoEstado[p.estado] ?? p.estado }}</span>
        </article>
        <NuxtLink class="boton secundario" to="/clinica/nueva">Dar de alta otra clínica</NuxtLink>
      </template>
      <div v-else class="tarjeta formulario">
        <p class="mensaje">Todavía no tenés una clínica en Vete.</p>
        <NuxtLink class="boton" to="/clinica/nueva">Dar de alta mi clínica</NuxtLink>
      </div>
      <NuxtLink v-if="yo.usuario.rol === 'admin'" class="boton secundario" to="/admin/prestadores">
        Aprobar altas pendientes
      </NuxtLink>
    </section>
    <p v-else class="mensaje">Cargando…</p>
  </main>
</template>

<style scoped>
.encabezado {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
}
h2 {
  font-size: 1rem;
  margin: 0.5rem 0 0;
  color: var(--texto-suave);
}
.clinica {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
}
.clinica small {
  display: block;
  color: var(--texto-suave);
}
</style>
