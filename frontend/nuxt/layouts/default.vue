<script setup lang="ts">
const sesion = useSesion()
const route = useRoute()
const { oscuro, modo, iniciar: iniciarTema } = useTema()
const menuTema = ref(false)
const cajaTema = ref<HTMLElement | null>(null)

function cerrarMenuTema(e: Event) {
  if (menuTema.value && cajaTema.value && !cajaTema.value.contains(e.target as Node)) menuTema.value = false
}
watch(modo, () => (menuTema.value = false))
onBeforeUnmount(() => document.removeEventListener('click', cerrarMenuTema))
const conSesion = ref(false)

onMounted(() => {
  iniciarTema()
  document.addEventListener('click', cerrarMenuTema)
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
      <div class="derecha">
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
      <div ref="cajaTema" class="caja-tema">
        <button
          class="tema"
          type="button"
          :aria-expanded="menuTema"
          aria-haspopup="true"
          aria-label="Elegir modo claro u oscuro"
          title="Modo claro u oscuro"
          @click="menuTema = !menuTema"
        >
          <span aria-hidden="true">{{ modo === 'auto' ? '🌓' : oscuro ? '🌙' : '☀️' }}</span>
          <span class="tema-texto">{{ modo === 'auto' ? 'Auto' : oscuro ? 'Oscuro' : 'Claro' }}</span>
        </button>
        <div v-if="menuTema" class="menu-tema tarjeta">
          <strong>Modo de color</strong>
          <SelectorTema />
        </div>
      </div>
      </div>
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
  background: var(--barra-bg);
  border-bottom: 1px solid var(--barra-borde);
}
.marca {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-weight: 800;
  font-size: 1.1rem;
  color: var(--marca);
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
  color: var(--barra-texto);
  opacity: 0.75;
  text-decoration: none;
}
.arriba a.router-link-active {
  opacity: 1;
  font-weight: 700;
  color: var(--marca);
  text-decoration: underline;
  text-decoration-color: var(--destacado);
  text-decoration-thickness: 3px;
  text-underline-offset: 6px;
}
.derecha {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  min-width: 0;
}
.caja-tema {
  position: relative;
  flex-shrink: 0;
}
.tema {
  display: flex;
  align-items: center;
  gap: 0.3rem;
  height: 34px;
  padding: 0 0.7rem;
  border-radius: 999px;
  border: 1px solid var(--borde-control);
  background: var(--superficie);
  color: var(--texto);
  font: inherit;
  font-size: 0.85rem;
  font-weight: 600;
  cursor: pointer;
}
.menu-tema {
  position: absolute;
  top: calc(100% + 0.5rem);
  right: 0;
  z-index: 30;
  display: grid;
  gap: 0.6rem;
  width: min(270px, 90vw);
  box-shadow: 0 8px 24px rgb(0 0 0 / 0.18);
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
    background: var(--barra-bg);
    border-top: 1px solid var(--barra-borde);
    box-shadow: var(--sombra);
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
    color: var(--marca);
    font-weight: 700;
  }
  .abajo a.router-link-active:not([href='/']) span,
  .abajo a.activa span {
    filter: none;
  }
}
</style>
