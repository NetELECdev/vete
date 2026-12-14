<script setup lang="ts">
const sesion = useSesion()
const conSesion = ref(false)

onMounted(() => {
  conSesion.value = !!sesion.leer()
  if (conSesion.value && !sesion.yo.value) useApi().cargarYo().catch(() => {})
})

watch(
  () => sesion.yo.value,
  () => (conSesion.value = !!sesion.leer()),
)
</script>

<template>
  <div>
    <header class="barra">
      <NuxtLink to="/explorar" class="marca">
        <img src="/icono.svg" alt="" width="28" height="28" />
        Vete
      </NuxtLink>
      <nav>
        <NuxtLink to="/explorar">Explorar</NuxtLink>
        <NuxtLink to="/adopciones">Adoptar</NuxtLink>
        <NuxtLink to="/campanas">Campañas</NuxtLink>
        <NuxtLink to="/alimentos">Alimentos</NuxtLink>
        <NuxtLink to="/guias">Primeros auxilios</NuxtLink>
        <NuxtLink v-if="conSesion" to="/inicio">Mi cuenta</NuxtLink>
        <NuxtLink v-else to="/ingresar">Ingresar</NuxtLink>
      </nav>
    </header>
    <slot />
  </div>
</template>

<style scoped>
.barra {
  position: sticky;
  top: 0;
  z-index: 10;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0.6rem 1rem;
  background: var(--accion);
  border-bottom: 3px solid var(--acento);
}
.marca {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-weight: 700;
  color: var(--accion-texto);
  text-decoration: none;
}
nav {
  display: flex;
  gap: 1rem;
  overflow-x: auto;
  white-space: nowrap;
  margin-left: 1rem;
}
nav a {
  color: var(--accion-texto);
  opacity: 0.8;
  text-decoration: none;
}
nav a.router-link-active {
  opacity: 1;
  font-weight: 600;
  text-decoration: underline;
  text-decoration-color: var(--destacado);
  text-decoration-thickness: 2px;
  text-underline-offset: 6px;
}
</style>
