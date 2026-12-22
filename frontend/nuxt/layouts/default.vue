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
onBeforeUnmount(() => {
  document.removeEventListener('click', cerrarMenuTema)
  document.removeEventListener('click', cerrarMenuPerfil)
})
const conSesion = ref(false)
const { perfiles, actual, cambiar, guardar } = usePerfil()
const menuPerfil = ref(false)
const cajaPerfil = ref<HTMLElement | null>(null)

interface Enlace {
  a: string
  texto: string
  icono: string
  exacto?: boolean
}

const PUBLICO: Enlace[] = [
  { a: '/explorar', texto: 'Explorar', icono: 'compass' },
  { a: '/perdidas', texto: 'Perdidas', icono: 'search' },
  { a: '/adopciones', texto: 'Adoptar', icono: 'home-heart' },
  { a: '/campanas', texto: 'Campañas', icono: 'heart-handshake' },
  { a: '/alimentos', texto: 'Alimentos', icono: 'bowl' },
  { a: '/aprender', texto: 'Aprender', icono: 'book' },
]

const perfilEnUso = computed(() => (conSesion.value ? actual.value : null))

/** Enlaces de arriba (compu) según el perfil. */
const enlacesArriba = computed<Enlace[]>(() => {
  const p = perfilEnUso.value
  if (p?.tipo === 'negocio') {
    return [
      { a: p.inicio, texto: 'Panel', icono: 'clipboard-list' },
      { a: `/p/${p.negocio!.id}`, texto: 'Ficha pública', icono: 'building-store' },
      { a: '/inicio', texto: 'Mi cuenta', icono: 'user' },
    ]
  }
  if (p?.tipo === 'admin') {
    return [
      { a: '/admin', texto: 'Panel', icono: 'chart-bar', exacto: true },
      { a: '/admin/prestadores', texto: 'Negocios', icono: 'building-store' },
      { a: '/admin/moderacion', texto: 'Moderación', icono: 'flag' },
      { a: '/admin/contenidos', texto: 'Contenidos', icono: 'book' },
      { a: '/admin/lugares', texto: 'Lugares', icono: 'trees' },
      { a: '/inicio', texto: 'Mi cuenta', icono: 'user' },
    ]
  }
  return [...PUBLICO, conSesion.value ? { a: '/inicio', texto: 'Mi cuenta', icono: 'user' } : { a: '/ingresar', texto: 'Ingresar', icono: 'user' }]
})

/** Barra de abajo (celular) según el perfil. */
const enlacesAbajo = computed<Enlace[]>(() => {
  const p = perfilEnUso.value
  if (p?.tipo === 'negocio') {
    return [
      { a: p.inicio, texto: 'Panel', icono: 'clipboard-list' },
      { a: `/p/${p.negocio!.id}`, texto: 'Ficha', icono: 'building-store' },
      { a: '/explorar', texto: 'Explorar', icono: 'compass' },
      { a: '/inicio', texto: 'Cuenta', icono: 'user' },
    ]
  }
  if (p?.tipo === 'admin') {
    return [
      { a: '/admin', texto: 'Panel', icono: 'chart-bar', exacto: true },
      { a: '/admin/prestadores', texto: 'Negocios', icono: 'building-store' },
      { a: '/admin/moderacion', texto: 'Moderación', icono: 'flag' },
      { a: '/admin/contenidos', texto: 'Contenidos', icono: 'book' },
      { a: '/admin/lugares', texto: 'Lugares', icono: 'trees' },
    ]
  }
  return [
    { a: '/', texto: 'Inicio', icono: 'home', exacto: true },
    { a: '/explorar', texto: 'Explorar', icono: 'compass' },
    { a: '/adopciones', texto: 'Adoptar', icono: 'home-heart' },
    { a: '/aprender', texto: 'Aprender', icono: 'book' },
    conSesion.value ? { a: '/inicio', texto: 'Mi cuenta', icono: 'user' } : { a: '/ingresar', texto: 'Ingresar', icono: 'user' },
  ]
})

const inicioMarca = computed(() => perfilEnUso.value?.inicio ?? '/')

function activo(e: Enlace) {
  const ruta = route.path.replace(/\/$/, '') || '/'
  const destino = e.a.split('?')[0]!
  return e.exacto ? ruta === destino : ruta === destino || ruta.startsWith(`${destino}/`)
}

function elegirPerfil(clave: string) {
  menuPerfil.value = false
  cambiar(clave)
}

function cerrarMenuPerfil(e: Event) {
  if (menuPerfil.value && cajaPerfil.value && !cajaPerfil.value.contains(e.target as Node)) menuPerfil.value = false
}

// Entrar directo al panel de un negocio o a /admin deja ese perfil elegido.
watch(
  () => [route.path, perfiles.value.length] as const,
  ([ruta]) => {
    const m = /^\/negocio\/([0-9a-f-]{36})/i.exec(ruta)
    if (m && perfiles.value.some((p) => p.clave === `negocio:${m[1]}`)) guardar(`negocio:${m[1]}`)
    else if (ruta.startsWith('/admin') && perfiles.value.some((p) => p.tipo === 'admin')) guardar('admin')
    menuPerfil.value = false
  },
  { immediate: true },
)

onMounted(() => {
  iniciarTema()
  document.addEventListener('click', cerrarMenuTema)
  document.addEventListener('click', cerrarMenuPerfil)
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
      <NuxtLink :to="inicioMarca" class="marca">
        <img src="/icono.svg" alt="" width="28" height="28" />
        Vete
      </NuxtLink>
      <div class="derecha">
      <nav class="arriba" :class="{ 'con-sesion': conSesion }">
        <NuxtLink v-for="e in enlacesArriba" :key="e.a + e.texto" :to="e.a" :class="{ activa: activo(e) }">{{ e.texto }}</NuxtLink>
      </nav>
      <div v-if="perfilEnUso && perfiles.length > 1" ref="cajaPerfil" class="caja-perfil">
        <button
          class="perfil"
          type="button"
          :aria-expanded="menuPerfil"
          aria-haspopup="true"
          :title="`Perfil: ${perfilEnUso.nombre}`"
          @click="menuPerfil = !menuPerfil"
        >
          <Icono :nombre="perfilEnUso.icono" tam="17" />
          <span class="perfil-texto">{{ perfilEnUso.nombre }}</span>
          <Icono nombre="chevron-down" tam="14" />
        </button>
        <div v-if="menuPerfil" class="menu-perfil tarjeta" role="menu">
          <strong>Usar Vete como</strong>
          <button
            v-for="p in perfiles"
            :key="p.clave"
            type="button"
            role="menuitemradio"
            :aria-checked="p.clave === perfilEnUso.clave"
            :class="{ activa: p.clave === perfilEnUso.clave }"
            @click="elegirPerfil(p.clave)"
          >
            <span class="perfil-icono"><Icono :nombre="p.icono" tam="20" /></span>
            <span>
              {{ p.nombre }}
              <small>{{ p.detalle }}<template v-if="p.negocio && p.negocio.estado !== 'aprobado'"> · En revisión</template></small>
            </span>
          </button>
          <NuxtLink class="sumar" to="/negocio/nuevo" @click="menuPerfil = false"><Icono nombre="building-store" /> Sumar un negocio</NuxtLink>
        </div>
      </div>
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
          <Icono :nombre="modo === 'auto' ? 'sun-moon' : oscuro ? 'moon' : 'sun'" tam="17" />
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
    <nav class="abajo" aria-label="Navegación principal" :style="{ gridTemplateColumns: `repeat(${enlacesAbajo.length}, 1fr)` }">
      <NuxtLink v-for="e in enlacesAbajo" :key="e.a + e.texto" :to="e.a" :class="{ activa: activo(e) }"><Icono :nombre="e.icono" tam="23" />{{ e.texto }}</NuxtLink>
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
.arriba a.activa {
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
.caja-perfil {
  position: relative;
  flex-shrink: 1;
  min-width: 0;
}
.perfil {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  height: 34px;
  max-width: 100%;
  padding: 0 0.6rem 0 0.7rem;
  border-radius: 999px;
  border: 1px solid var(--marca);
  background: var(--superficie);
  color: var(--marca);
  font: inherit;
  font-size: 0.85rem;
  font-weight: 700;
  cursor: pointer;
}
.perfil-texto {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 12rem;
}
.menu-perfil {
  position: absolute;
  top: calc(100% + 0.5rem);
  right: 0;
  z-index: 30;
  display: grid;
  gap: 0.4rem;
  width: min(290px, 92vw);
  box-shadow: 0 8px 24px rgb(0 0 0 / 0.18);
}
.menu-perfil button {
  display: flex;
  align-items: center;
  gap: 0.65rem;
  padding: 0.55rem 0.7rem;
  font: inherit;
  text-align: left;
  color: var(--texto);
  background: var(--superficie);
  border: 1px solid var(--borde-control);
  border-radius: var(--radio-control);
  cursor: pointer;
}
.menu-perfil button.activa {
  border: 2px solid var(--marca);
  font-weight: 700;
}
.menu-perfil small {
  display: block;
  font-weight: 400;
  color: var(--texto-suave);
}
.perfil-icono {
  display: grid;
  place-items: center;
  width: 34px;
  height: 34px;
  flex-shrink: 0;
  border-radius: var(--radio-icono);
  background: var(--acento-suave);
  color: var(--marca);
}
.menu-perfil .sumar {
  font-size: 0.9rem;
  color: var(--marca);
  padding: 0.3rem 0.2rem 0;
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
  .arriba a:not(:last-child),
  .arriba.con-sesion {
    display: none;
  }
  .perfil-texto {
    max-width: 8.5rem;
  }
  .caja-perfil ~ .caja-tema .tema-texto {
    display: none;
  }
  .abajo {
    position: fixed;
    inset: auto 0 0 0;
    z-index: 10;
    display: grid;
    padding: 0.35rem 0 calc(0.35rem + env(safe-area-inset-bottom));
    background: var(--barra-bg);
    border-top: 1px solid var(--barra-borde);
    box-shadow: var(--sombra);
  }
  .abajo a {
    display: grid;
    justify-items: center;
    gap: 0.15rem;
    font-size: 0.7rem;
    color: var(--texto-suave);
    text-decoration: none;
  }

  .abajo a.activa {
    color: var(--marca);
    font-weight: 700;
  }
}
</style>
