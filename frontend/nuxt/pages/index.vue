<script setup lang="ts">
useHead({
  title: 'Vete · Todo para tu mascota',
  meta: [
    {
      name: 'description',
      content: 'Turnos con veterinarias, historia clínica y vacunas, paseadores, comercios, adopciones y consejos para tu mascota.',
    },
  ],
})

interface MascotaInicio {
  id: string
  nombre: string
  especie: string
  foto: string | null
}
interface Acceso {
  icono: string
  texto: string
  a: string
}

const GRUPOS: { titulo: string; accesos: Acceso[] }[] = [
  {
    titulo: 'Salud',
    accesos: [
      { icono: 'stethoscope', texto: 'Veterinarias', a: '/explorar?tipo=veterinaria' },
      { icono: 'clipboard-heart', texto: 'Historia y vacunas', a: '/inicio' },
      { icono: 'microscope', texto: 'Especialistas', a: '/explorar?tipo=especialista' },
      { icono: 'first-aid-kit', texto: 'Primeros auxilios', a: '/guias' },
    ],
  },
  {
    titulo: 'Cuidado',
    accesos: [
      { icono: 'dog', texto: 'Paseos y guarderías', a: '/explorar?tipo=cuidadores' },
      { icono: 'scissors', texto: 'Peluquería', a: '/explorar?tipo=peluqueria' },
      { icono: 'school', texto: 'Adiestradores', a: '/explorar?tipo=adiestrador' },
      { icono: 'shopping-cart', texto: 'Pet shops', a: '/explorar?tipo=petshop' },
      { icono: 'bowl', texto: 'Comparar alimentos', a: '/alimentos' },
    ],
  },
  {
    titulo: 'Comunidad',
    accesos: [
      { icono: 'search', texto: 'Perdidas y encontradas', a: '/perdidas' },
      { icono: 'home-heart', texto: 'Adoptar', a: '/adopciones' },
      { icono: 'heart-handshake', texto: 'Campañas', a: '/campanas' },
      { icono: 'paw', texto: 'Refugios', a: '/explorar?tipo=refugio' },
      { icono: 'candle', texto: 'Memorial', a: '/memorial' },
    ],
  },
  {
    titulo: 'Descubrí',
    accesos: [
      { icono: 'trees', texto: 'Lugares pet friendly', a: '/lugares' },
      { icono: 'message-circle', texto: 'Asistente', a: '/asistente' },
      { icono: 'book', texto: 'Consejos', a: '/aprender?tipo=consejo' },
      { icono: 'medal', texto: 'Programas', a: '/aprender?tipo=programa' },
      { icono: 'building-store', texto: 'Sumá tu negocio', a: '/negocio/nuevo' },
    ],
  },
]

const DESTACADOS = [
  { icono: 'stethoscope', titulo: 'Pedir turno', texto: 'Veterinarias cerca', a: '/explorar?tipo=veterinaria' },
  { icono: 'dog', titulo: 'Paseos y guarderías', texto: 'Cuidadores de confianza', a: '/explorar?tipo=cuidadores' },
  { icono: 'search', titulo: 'Perdidas', texto: 'Y encontradas', a: '/perdidas' },
  { icono: 'home-heart', titulo: 'Adoptar', texto: 'Refugios y rescatistas', a: '/adopciones' },
]

const api = useApi()
const sesion = useSesion()
const conSesion = ref(false)
const montado = ref(false)
const mascotas = ref<MascotaInicio[] | null>(null)
const pregunta = ref('')

function preguntar() {
  const q = pregunta.value.trim()
  navigateTo(q ? { path: '/asistente', query: { q } } : '/asistente')
}

onMounted(async () => {
  if (!localStorage.getItem('vete_bienvenida')) {
    await navigateTo('/intro', { replace: true })
    return
  }
  api.get('/salud').catch(() => {})
  conSesion.value = !!sesion.leer()
  montado.value = true
  if (!conSesion.value) return
  try {
    mascotas.value = await api.get<MascotaInicio[]>('/mis-mascotas')
  } catch {
    mascotas.value = []
  }
})
</script>

<template>
  <main class="pagina inicio">
    <ClientOnly>
      <p v-if="$route.query.cuenta === 'borrada'" class="mensaje ok">Borramos tu cuenta. Gracias por haber usado Vete.</p>
    </ClientOnly>
    <section class="hero">
      <p v-if="sesion.yo.value?.usuario.nombre" class="saludo">Hola, {{ sesion.yo.value.usuario.nombre }}</p>
      <h1>¿Qué necesita hoy tu mascota?</h1>
      <form class="pregunta" role="search" @submit.prevent="preguntar">
        <Icono nombre="message-circle" tam="20" class="pregunta-icono" />
        <input v-model="pregunta" type="text" maxlength="300" placeholder="Preguntale algo al asistente de Vete" aria-label="Pregunta para el asistente" />
        <button class="boton" type="submit">Preguntar</button>
      </form>
    </section>

    <nav class="destacados" aria-label="Lo más usado">
      <NuxtLink v-for="(d, i) in DESTACADOS" :key="d.a" :to="d.a" :class="['tile', `tile-${i + 1}`]">
        <span class="tile-icono"><Icono :nombre="d.icono" tam="26" /></span>
        <strong>{{ d.titulo }}</strong>
        <small>{{ d.texto }}</small>
      </NuxtLink>
    </nav>

    <section v-if="conSesion && mascotas" class="mascotas">
      <NuxtLink v-if="!mascotas.length" to="/inicio" class="tarjeta primera">
        <span class="grande"><Icono nombre="dog" tam="30" /></span>
        <span>
          <strong>Sumá a tu primera mascota</strong>
          <small>Guardá sus vacunas, pesos y turnos en un solo lugar.</small>
        </span>
      </NuxtLink>
      <template v-else>
        <h2>Mis mascotas</h2>
        <div class="carrusel">
          <NuxtLink v-for="m in mascotas" :key="m.id" :to="`/mascota/${m.id}`" class="mascota">
            <img v-if="m.foto" :src="m.foto" alt="" />
            <span v-else class="avatar" aria-hidden="true"><Icono :nombre="ICONO_ESPECIE[m.especie] ?? 'paw'" /></span>
            {{ m.nombre }}
          </NuxtLink>
          <NuxtLink to="/inicio" class="mascota">
            <span class="avatar mas" aria-hidden="true">＋</span>
            Agregar
          </NuxtLink>
        </div>
      </template>
    </section>
    <NuxtLink v-else-if="montado && !conSesion" to="/ingresar?modo=registro" class="tarjeta primera">
      <span class="grande"><Icono nombre="paw" tam="30" /></span>
      <span>
        <strong>Creá tu cuenta gratis</strong>
        <small>Para pedir turnos, guardar la libreta sanitaria y recibir recordatorios.</small>
      </span>
    </NuxtLink>

    <section v-for="g in GRUPOS" :key="g.titulo" class="grupo">
      <h2>{{ g.titulo }}</h2>
      <div class="grilla">
        <NuxtLink v-for="a in g.accesos" :key="a.a" :to="a.a" class="acceso">
          <span class="icono"><Icono :nombre="a.icono" tam="26" /></span>
          {{ a.texto }}
        </NuxtLink>
      </div>
    </section>
    <footer class="pie">
      <NuxtLink to="/privacidad">Política de privacidad</NuxtLink>
    </footer>
  </main>
</template>

<style scoped>
.pie {
  padding: 1rem 0 0.5rem;
  text-align: center;
  font-size: 0.85rem;
}
.pie a {
  color: var(--texto-suave);
}
.inicio {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 1.25rem;
}
.hero h1 {
  margin: 0 0 0.85rem;
  font-size: 1.6rem;
  line-height: 1.2;
  letter-spacing: -0.01em;
  color: var(--marca);
}
.saludo {
  margin: 0 0 0.2rem;
  color: var(--texto-suave);
}
.destacados {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.75rem;
}
.tile {
  display: grid;
  align-content: start;
  gap: 0.2rem;
  min-height: 118px;
  padding: 0.95rem;
  border-radius: var(--radio);
  border: 1px solid var(--borde);
  box-shadow: var(--sombra);
  text-decoration: none;
  transition: transform 0.15s;
}
.tile:hover {
  transform: translateY(-2px);
}
.tile strong {
  font-size: 1.05rem;
}
.tile small {
  opacity: 0.85;
}
.tile-icono {
  display: grid;
  place-items: center;
  width: 44px;
  height: 44px;
  margin-bottom: 0.4rem;
  border-radius: 12px;
  background: rgb(255 255 255 / 0.14);
}
.tile-2 .tile-icono {
  background: rgb(0 0 0 / 0.07);
}
.tile-3 .tile-icono,
.tile-4 .tile-icono {
  background: var(--bg);
  color: var(--marca);
}
.tile-1 {
  background: var(--tile-1-bg);
  color: var(--tile-1-texto);
  border-color: transparent;
}
.tile-2 {
  background: var(--tile-2-bg);
  color: var(--tile-2-texto);
  border-color: transparent;
}
.tile-3 {
  background: var(--tile-3-bg);
  color: var(--tile-3-texto);
}
.tile-4 {
  background: var(--tile-4-bg);
  color: var(--tile-4-texto);
}
@media (min-width: 721px) {
  .destacados {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }
}
.pregunta {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.3rem 0.3rem 0.3rem 0.75rem;
  background: var(--superficie);
  border: 2px solid var(--destacado);
  border-radius: 999px;
}
.pregunta input {
  flex: 1;
  min-width: 0;
  font: inherit;
  color: var(--texto);
  background: transparent;
  border: none;
  outline: none;
}
.pregunta-icono {
  color: var(--marca);
}
.pregunta .boton {
  border-radius: 999px;
  padding: 0.5rem 0.9rem;
}
.pregunta:focus-within {
  outline: 2px solid var(--marca);
  outline-offset: 2px;
}
h2 {
  margin: 0 0 0.6rem;
  font-size: 1.05rem;
}
.primera {
  display: flex;
  gap: 0.85rem;
  align-items: center;
  color: inherit;
  text-decoration: none;
  border-left: 4px solid var(--destacado);
}
.primera span:last-child {
  display: grid;
  gap: 0.2rem;
}
.primera small {
  color: var(--texto-suave);
}
.grande {
  font-size: 2.2rem;
}
.carrusel {
  display: flex;
  gap: 0.85rem;
  overflow-x: auto;
  padding-bottom: 0.25rem;
}
.mascota {
  display: grid;
  justify-items: center;
  gap: 0.3rem;
  min-width: 68px;
  font-size: 0.85rem;
  color: var(--texto);
  text-decoration: none;
}
.mascota img,
.avatar {
  width: 60px;
  height: 60px;
  border-radius: 50%;
  object-fit: cover;
  border: 2px solid var(--acento);
}
.avatar {
  display: grid;
  place-items: center;
  font-size: 1.8rem;
  background: var(--acento-suave);
}
.avatar.mas {
  border-style: dashed;
  background: transparent;
  color: var(--accion);
}
.grilla {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 0.75rem 0.5rem;
}
.acceso {
  display: grid;
  justify-items: center;
  align-content: start;
  gap: 0.35rem;
  text-align: center;
  font-size: 0.8rem;
  line-height: 1.2;
  color: var(--texto);
  text-decoration: none;
}
.acceso .icono {
  display: grid;
  place-items: center;
  width: 56px;
  height: 56px;
  border-radius: var(--radio-icono);
  color: var(--marca);
  background: var(--superficie);
  border: 1px solid var(--borde);
  box-shadow: var(--sombra);
}
.acceso:hover .icono,
.acceso:focus-visible .icono {
  border-color: var(--acento);
  background: var(--acento-suave);
}
@media (max-width: 360px) {
  .grilla {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}
</style>
