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
  background: var(--superficie);
  border-bottom: 1px solid var(--borde);
}
.marca {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-weight: 700;
  color: var(--accion);
  text-decoration: none;
}
nav {
  display: flex;
  gap: 1rem;
}
nav a {
  color: var(--texto-suave);
  text-decoration: none;
}
nav a.router-link-active {
  color: var(--accion);
  font-weight: 600;
}
</style>
