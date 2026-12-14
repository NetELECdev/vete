<script setup lang="ts">
definePageMeta({ layout: false })
useHead({ title: 'Bienvenida · Vete' })

const PASOS = [
  {
    icono: 'paw',
    titulo: 'Todo para tu mascota, en un solo lugar',
    texto: 'Veterinarias, paseadores, comercios y refugios cerca tuyo. Podés mirar todo sin crear una cuenta.',
  },
  {
    icono: 'stethoscope',
    titulo: 'Su salud, siempre a mano',
    texto: 'Pedí turnos online, guardá vacunas, pesos y recetas, y recibí recordatorios antes de cada dosis.',
  },
  {
    icono: 'dog',
    titulo: 'Cuidados del día a día',
    texto: 'Reservá paseos y guarderías, seguí el recorrido del paseo en el mapa y compartí la mascota con tu familia.',
  },
  {
    icono: 'home-heart',
    titulo: 'Una comunidad que ayuda',
    texto: 'Adoptá, sumate a campañas de refugios y aprendé con consejos y programas de adiestramiento.',
  },
]

const paso = ref(0)
const ultimo = computed(() => paso.value === PASOS.length - 1)
let inicioToque = 0

function terminar(destino: string) {
  localStorage.setItem('vete_bienvenida', '1')
  navigateTo(destino, { replace: true })
}

function siguiente() {
  if (ultimo.value) terminar('/')
  else paso.value++
}

function tocar(e: TouchEvent) {
  inicioToque = e.changedTouches[0]?.clientX ?? 0
}
function soltar(e: TouchEvent) {
  const dx = (e.changedTouches[0]?.clientX ?? 0) - inicioToque
  if (dx < -50 && !ultimo.value) paso.value++
  if (dx > 50 && paso.value > 0) paso.value--
}

onMounted(() => {
  useApi().get('/salud').catch(() => {})
})
</script>

<template>
  <main class="intro" @touchstart.passive="tocar" @touchend.passive="soltar">
    <header>
      <span class="marca"><img src="/icono.svg" alt="" width="28" height="28" /> Vete</span>
      <button v-if="!ultimo" class="saltar" type="button" @click="terminar('/')">Saltar</button>
    </header>

    <section class="contenido" aria-live="polite">
      <div class="ilustracion"><Icono :nombre="PASOS[paso]!.icono" tam="76" :grosor="1.5" /></div>
      <h1>{{ PASOS[paso]!.titulo }}</h1>
      <p>{{ PASOS[paso]!.texto }}</p>
    </section>

    <footer>
      <div class="puntos" role="tablist" aria-label="Pasos de la bienvenida">
        <button
          v-for="(p, i) in PASOS"
          :key="i"
          type="button"
          role="tab"
          :aria-selected="i === paso"
          :aria-label="`Paso ${i + 1} de ${PASOS.length}`"
          :class="{ activo: i === paso }"
          @click="paso = i"
        />
      </div>
      <button class="boton" type="button" @click="siguiente">{{ ultimo ? 'Empezar' : 'Siguiente' }}</button>
      <button v-if="ultimo" class="enlace claro" type="button" @click="terminar('/ingresar?modo=registro')">Crear mi cuenta</button>
      <button v-if="ultimo" class="enlace claro" type="button" @click="terminar('/ingresar')">Ya tengo cuenta</button>
    </footer>
  </main>
</template>

<style scoped>
.intro {
  min-height: 100dvh;
  display: grid;
  grid-template-rows: auto 1fr auto;
  max-width: 480px;
  margin: 0 auto;
  padding: 1rem 1.25rem 2rem;
  background: var(--bg);
  color: var(--texto);
}
:global(body:has(.intro)) {
  background: var(--bg);
}
header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.marca {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-weight: 800;
  color: var(--marca);
}
.saltar {
  background: none;
  border: none;
  font: inherit;
  color: var(--texto-suave);
  cursor: pointer;
}
.contenido {
  display: grid;
  align-content: center;
  justify-items: center;
  text-align: center;
  gap: 0.75rem;
}
.ilustracion {
  display: grid;
  place-items: center;
  width: 160px;
  height: 160px;
  border-radius: 50%;
  color: var(--tile-1-texto);
  background: var(--tile-1-bg);
  border: 4px solid var(--destacado);
  box-shadow: var(--sombra);
}
h1 {
  margin: 0.75rem 0 0;
  font-size: 1.5rem;
}
p {
  margin: 0;
  max-width: 34ch;
  color: var(--texto-suave);
  line-height: 1.5;
}
footer {
  display: grid;
  gap: 0.75rem;
  justify-items: center;
}
footer .boton {
  width: 100%;
}
.puntos {
  display: flex;
  gap: 0.5rem;
  margin-bottom: 0.5rem;
}
.puntos button {
  width: 10px;
  height: 10px;
  padding: 0;
  border: none;
  border-radius: 999px;
  background: var(--borde-control);
  cursor: pointer;
  transition: width 0.2s;
}
.puntos button.activo {
  width: 26px;
  background: var(--marca);
}
.enlace.claro {
  color: var(--marca);
}
</style>
