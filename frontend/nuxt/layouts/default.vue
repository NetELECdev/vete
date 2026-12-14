<script setup lang="ts">
const sesion = useSesion()
const route = useRoute()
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
      <NuxtLink to="/" class="marca">
        <img src="/icono.svg" alt="" width="28" height="28" />
        Vete
      </NuxtLink>
      <nav class="arriba">
        <NuxtLink to="/explorar">Explorar</NuxtLink>
        <NuxtLink to="/perdidas">Perdidas</NuxtLink>
        <NuxtLink to="/adopciones">Adoptar</NuxtLink>
        <NuxtLink to="/campanas">Campañas</NuxtLink>
        <NuxtLink to="/alimentos">Alimentos</NuxtLink>
        <NuxtLink to="/aprender">Aprender</NuxtLink>
        <NuxtLink v-if="conSesion" to="/inicio">Mi cuenta</NuxtLink>
        <NuxtLink v-else to="/ingresar">Ingresar</NuxtLink>
      </nav>
    </header>
    <slot />
    <nav class="abajo" aria-label="Navegación principal">
      <NuxtLink to="/" :class="{ activa: route.path === '/' }"><span aria-hidden="true">🏠</span>Inicio</NuxtLink>
      <NuxtLink to="/explorar"><span aria-hidden="true">🔎</span>Explorar</NuxtLink>
      <NuxtLink to="/adopciones"><span aria-hidden="true">🏡</span>Adoptar</NuxtLink>
      <NuxtLink to="/aprender"><span aria-hidden="true">📚</span>Aprender</NuxtLink>
      <NuxtLink v-if="conSesion" to="/inicio"><span aria-hidden="true">👤</span>Mi cuenta</NuxtLink>
      <NuxtLink v-else to="/ingresar"><span aria-hidden="true">👤</span>Ingresar</NuxtLink>
    </nav>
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
.arriba {
  display: flex;
  gap: 1rem;
  overflow-x: auto;
  white-space: nowrap;
  margin-left: 1rem;
}
.arriba a {
  color: var(--accion-texto);
  opacity: 0.8;
  text-decoration: none;
}
.arriba a.router-link-active {
  opacity: 1;
  font-weight: 600;
  text-decoration: underline;
  text-decoration-color: var(--destacado);
  text-decoration-thickness: 2px;
  text-underline-offset: 6px;
}
.abajo {
  display: none;
}
@media (max-width: 720px) {
  .arriba a:not(:last-child) {
    display: none;
  }
  .abajo {
    position: fixed;
    inset: auto 0 0 0;
    z-index: 10;
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    padding: 0.35rem 0 calc(0.35rem + env(safe-area-inset-bottom));
    background: var(--superficie);
    border-top: 1px solid var(--borde);
    box-shadow: 0 -2px 8px rgb(0 0 0 / 0.06);
  }
  .abajo a {
    display: grid;
    justify-items: center;
    gap: 0.1rem;
    font-size: 0.7rem;
    color: var(--texto-suave);
    text-decoration: none;
  }
  .abajo a span {
    font-size: 1.25rem;
    filter: grayscale(0.6);
  }
  .abajo a.router-link-active:not([href='/']),
  .abajo a.activa {
    color: var(--accion);
    font-weight: 600;
  }
  .abajo a.router-link-active:not([href='/']) span,
  .abajo a.activa span {
    filter: none;
  }
}
</style>
