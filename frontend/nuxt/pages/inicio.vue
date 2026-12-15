<script setup lang="ts">
definePageMeta({ middleware: 'auth' })
useHead({ title: 'Mi cuenta · Vete' })

const sesion = useSesion()
const api = useApi()
const yo = sesion.yo

onMounted(() => {
  api.cargarYo().catch(() => {})
})

function salir() {
  sesion.cerrar()
  navigateTo('/', { replace: true })
}

const textoEstado: Record<string, string> = {
  pendiente: 'En revisión',
  aprobado: 'Publicado',
  rechazado: 'Rechazado',
  suspendido: 'Suspendido',
}

const { actual, cambiar, guardar } = usePerfil()
const route = useRoute()
const perfil = computed(() => actual.value?.tipo ?? 'tutor')

// Secciones del tutor que se muestran solo cuando tienen algo
const SECCIONES = [
  { clave: 'pedidos', titulo: 'Mis pedidos' },
  { clave: 'estadias', titulo: 'Alojamiento y guardería' },
  { clave: 'perdidas', titulo: 'Mis avisos de perdidas y encontradas' },
  { clave: 'lugares', titulo: 'Lugares pet friendly que sumé' },
  { clave: 'adopciones', titulo: 'Adopciones' },
  { clave: 'programas', titulo: 'Mis programas' },
  { clave: 'aportes', titulo: 'Mis aportes a campañas' },
  { clave: 'antecedentes', titulo: 'Mis antecedentes' },
  { clave: 'puntos', titulo: 'Mis puntos' },
] as const
const conDatos = ref<Record<string, boolean>>({})
function marcar(clave: string, vacio: boolean) {
  conDatos.value = { ...conDatos.value, [clave]: !vacio }
  if (!vacio && route.hash === `#${clave}`) nextTick(() => document.getElementById(clave)?.scrollIntoView({ behavior: 'smooth' }))
}
// Los antecedentes importan también cuando pidió adoptar
const visible = (clave: string) => conDatos.value[clave] || (clave === 'antecedentes' && conDatos.value.adopciones)

// Un link a una sección del tutor (#pedidos, #adopciones…) muestra la vista de tutor
watch(
  () => [route.hash, actual.value?.clave] as const,
  ([hash, clave]) => {
    if (hash && hash !== '#apariencia' && clave && clave !== 'tutor') guardar('tutor')
  },
  { immediate: true },
)

const textoRol: Record<string, string> = {
  titular: 'Titular',
  profesional: 'Profesional',
  recepcion: 'Recepción',
}
</script>

<template>
  <main class="pagina">
    <header class="encabezado">
      <h1>Hola{{ yo?.usuario.nombre ? `, ${yo.usuario.nombre}` : '' }}</h1>
      <button class="enlace" type="button" @click="salir">Salir</button>
    </header>

    <section v-if="yo" class="formulario">
      <template v-if="perfil === 'tutor'">
        <h2>Mis mascotas</h2>
        <NuxtLink to="/asistente" class="boton secundario"><Icono nombre="message-circle" /> Preguntale al asistente de cuidados</NuxtLink>
        <MisMascotas />

        <div v-for="sec in SECCIONES" v-show="visible(sec.clave)" :id="sec.clave" :key="sec.clave" class="formulario seccion">
          <h2>{{ sec.titulo }}</h2>
          <MisPedidos v-if="sec.clave === 'pedidos'" @vacio="(v) => marcar('pedidos', v)" />
          <MisEstadias v-else-if="sec.clave === 'estadias'" @vacio="(v) => marcar('estadias', v)" />
          <MisPerdidas v-else-if="sec.clave === 'perdidas'" @vacio="(v) => marcar('perdidas', v)" />
          <MisLugares v-else-if="sec.clave === 'lugares'" @vacio="(v) => marcar('lugares', v)" />
          <MisAdopciones v-else-if="sec.clave === 'adopciones'" @vacio="(v) => marcar('adopciones', v)" />
          <MisProgramas v-else-if="sec.clave === 'programas'" @vacio="(v) => marcar('programas', v)" />
          <MisAportes v-else-if="sec.clave === 'aportes'" @vacio="(v) => marcar('aportes', v)" />
          <MisAntecedentes v-else-if="sec.clave === 'antecedentes'" @vacio="(v) => marcar('antecedentes', v)" />
          <MisPuntos v-else-if="sec.clave === 'puntos'" @vacio="(v) => marcar('puntos', v)" />
        </div>

        <h2>Calendario del celular</h2>
        <CalendarioCelular />
      </template>

      <template v-else-if="perfil === 'negocio' && yo.prestadores.length">
        <h2>Mis negocios</h2>
        <button
          v-for="p in yo.prestadores"
          :key="p.id"
          type="button"
          class="tarjeta negocio"
          :class="{ actual: actual?.clave === `negocio:${p.id}` }"
          @click="cambiar(`negocio:${p.id}`)"
        >
          <div>
            <strong>{{ p.nombre }}</strong>
            <small>{{ TIPOS_PRESTADOR[p.tipo] ?? p.tipo }} · {{ textoRol[p.rol] ?? p.rol }}</small>
          </div>
          <span class="etiqueta" :data-estado="p.estado">{{ textoEstado[p.estado] ?? p.estado }}</span>
        </button>
        <NuxtLink class="boton secundario" to="/negocio/nuevo"><Icono nombre="building-store" /> Sumar otro negocio</NuxtLink>
      </template>

      <template v-else-if="perfil === 'admin'">
        <NuxtLink class="boton" to="/admin"><Icono nombre="chart-bar" /> Ir al panel de administración</NuxtLink>
      </template>

      <h2 id="apariencia">Apariencia</h2>
      <div class="tarjeta"><SelectorTema /></div>

      <h2>Mis datos</h2>
      <MisDatos />

      <p v-if="perfil === 'tutor' && !yo.prestadores.length" class="mensaje sumar">
        ¿Tenés una veterinaria, un pet shop, un refugio u ofrecés servicios para mascotas?
        <NuxtLink to="/negocio/nuevo">Sumá tu negocio</NuxtLink>
      </p>
      <p v-else-if="perfil === 'tutor'" class="mensaje sumar">
        Para manejar tus negocios, cambiá de perfil con el botón de arriba.
      </p>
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
  margin: 0.75rem 0 0;
  color: var(--texto-suave);
}
.seccion {
  gap: 0.85rem;
}
.negocio {
  width: 100%;
  font: inherit;
  text-align: left;
  cursor: pointer;
  color: inherit;
  text-decoration: none;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
}
.negocio.actual {
  border: 2px solid var(--marca);
}
.negocio small {
  display: block;
  color: var(--texto-suave);
}
.sumar {
  margin-top: 1rem;
  color: var(--texto-suave);
}
.sumar a {
  color: var(--accion);
  font-weight: 600;
}
</style>
