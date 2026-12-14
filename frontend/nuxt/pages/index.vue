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
      { icono: '🩺', texto: 'Veterinarias', a: '/explorar?tipo=veterinaria' },
      { icono: '📋', texto: 'Historia y vacunas', a: '/inicio' },
      { icono: '🔬', texto: 'Especialistas', a: '/explorar?tipo=especialista' },
      { icono: '🚑', texto: 'Primeros auxilios', a: '/guias' },
    ],
  },
  {
    titulo: 'Cuidado',
    accesos: [
      { icono: '🦮', texto: 'Paseos y guarderías', a: '/explorar?tipo=cuidadores' },
      { icono: '✂️', texto: 'Peluquería', a: '/explorar?tipo=peluqueria' },
      { icono: '🎓', texto: 'Adiestradores', a: '/explorar?tipo=adiestrador' },
      { icono: '🛒', texto: 'Pet shops', a: '/explorar?tipo=petshop' },
      { icono: '🥣', texto: 'Comparar alimentos', a: '/alimentos' },
    ],
  },
  {
    titulo: 'Comunidad',
    accesos: [
      { icono: '🔍', texto: 'Perdidas y encontradas', a: '/perdidas' },
      { icono: '🏡', texto: 'Adoptar', a: '/adopciones' },
      { icono: '🤝', texto: 'Campañas', a: '/campanas' },
      { icono: '🐾', texto: 'Refugios', a: '/explorar?tipo=refugio' },
      { icono: '🕯️', texto: 'Memorial', a: '/memorial' },
    ],
  },
  {
    titulo: 'Descubrí',
    accesos: [
      { icono: '🌳', texto: 'Lugares pet friendly', a: '/lugares' },
      { icono: '💬', texto: 'Asistente', a: '/asistente' },
      { icono: '📚', texto: 'Consejos', a: '/aprender?tipo=consejo' },
      { icono: '🏅', texto: 'Programas', a: '/aprender?tipo=programa' },
      { icono: '🏪', texto: 'Sumá tu negocio', a: '/negocio/nuevo' },
    ],
  },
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
    <section class="hero">
      <h1>
        {{ sesion.yo.value?.usuario.nombre ? `Hola, ${sesion.yo.value.usuario.nombre}` : 'Todo para tu mascota' }}
      </h1>
      <form class="pregunta" role="search" @submit.prevent="preguntar">
        <span aria-hidden="true">💬</span>
        <input v-model="pregunta" type="text" maxlength="300" placeholder="Preguntale algo al asistente de Vete" aria-label="Pregunta para el asistente" />
        <button class="boton destacado" type="submit">Preguntar</button>
      </form>
    </section>

    <section v-if="conSesion && mascotas" class="mascotas">
      <NuxtLink v-if="!mascotas.length" to="/inicio" class="tarjeta primera">
        <span class="grande" aria-hidden="true">🐶</span>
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
            <span v-else class="avatar" aria-hidden="true">{{ ICONO_ESPECIE[m.especie] ?? '🐾' }}</span>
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
      <span class="grande" aria-hidden="true">🐾</span>
      <span>
        <strong>Creá tu cuenta gratis</strong>
        <small>Para pedir turnos, guardar la libreta sanitaria y recibir recordatorios.</small>
      </span>
    </NuxtLink>

    <section v-for="g in GRUPOS" :key="g.titulo" class="grupo">
      <h2>{{ g.titulo }}</h2>
      <div class="grilla">
        <NuxtLink v-for="a in g.accesos" :key="a.a" :to="a.a" class="acceso">
          <span class="icono" aria-hidden="true">{{ a.icono }}</span>
          {{ a.texto }}
        </NuxtLink>
      </div>
    </section>
  </main>
</template>

<style scoped>
.inicio {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 1.25rem;
}
.hero {
  margin: -1.5rem -1rem 0;
  padding: 1.5rem 1rem 1.25rem;
  background: var(--accion);
  color: var(--accion-texto);
  border-radius: 0 0 var(--radio) var(--radio);
}
.hero h1 {
  margin: 0 0 0.85rem;
  font-size: 1.4rem;
}
.pregunta {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.3rem 0.3rem 0.3rem 0.75rem;
  background: var(--superficie);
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
.pregunta .boton {
  border-radius: 999px;
  padding: 0.5rem 0.9rem;
}
.pregunta:focus-within {
  outline: 2px solid var(--destacado);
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
  border-radius: 50%;
  font-size: 1.6rem;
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
