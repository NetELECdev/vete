<script setup lang="ts">
const route = useRoute()
const api = useApi()
const sesion = useSesion()

const prestador = ref<(PrestadorPublico & { email: string | null; servicios: ServicioPublico[] }) | null>(null)
const error = ref('')
const aviso = ref('')

useHead(() => ({ title: prestador.value ? `${prestador.value.nombre} · Vete` : 'Vete' }))

onMounted(async () => {
  const id = route.params.id
  if (!esUuid(id)) {
    error.value = 'No encontramos ese lugar'
    return
  }
  try {
    prestador.value = await api.get(`/publico/prestadores/${id}`)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
  }
})

const telefonoLink = computed(() => {
  const t = prestador.value?.telefono?.replace(/[^\d+]/g, '')
  return t ? `tel:${t}` : null
})

const mapaLink = computed(() => {
  const p = prestador.value
  if (!p || p.lat === null || p.lng === null) return null
  return `https://www.openstreetmap.org/?mlat=${p.lat}&mlon=${p.lng}#map=17/${p.lat}/${p.lng}`
})

function pedirTurno() {
  if (!sesion.leer()) {
    navigateTo({ path: '/ingresar', query: { volver: route.fullPath } })
    return
  }
  aviso.value = 'Muy pronto vas a poder pedir turno online desde acá.'
}
</script>

<template>
  <main class="pagina">
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-else-if="!prestador" class="mensaje">Cargando…</p>
    <template v-else>
      <h1>{{ prestador.nombre }}</h1>
      <p class="mensaje subtitulo">{{ TIPOS_PRESTADOR[prestador.tipo] ?? prestador.tipo }}</p>

      <section class="tarjeta datos">
        <p v-if="prestador.descripcion">{{ prestador.descripcion }}</p>
        <p v-if="prestador.direccion || prestador.localidad">
          {{ [prestador.direccion, prestador.localidad, prestador.provincia].filter(Boolean).join(', ') }}
        </p>
        <div class="acciones">
          <a v-if="telefonoLink" class="boton secundario" :href="telefonoLink">Llamar</a>
          <a v-if="mapaLink" class="boton secundario" :href="mapaLink" target="_blank" rel="noopener noreferrer">Cómo llegar</a>
          <button class="boton" type="button" @click="pedirTurno">Pedir turno</button>
        </div>
        <p v-if="aviso" class="mensaje ok">{{ aviso }}</p>
      </section>

      <section v-if="prestador.servicios.length">
        <h2>Servicios</h2>
        <ul class="servicios">
          <li v-for="s in prestador.servicios" :key="s.id" class="tarjeta">
            <div>
              <strong>{{ s.nombre }}</strong>
              <small v-if="s.descripcion">{{ s.descripcion }}</small>
            </div>
            <span>{{ formatoPrecio(s.precio) }}</span>
          </li>
        </ul>
      </section>
    </template>
  </main>
</template>

<style scoped>
.subtitulo {
  color: var(--texto-suave);
  margin: -0.75rem 0 1rem;
}
.datos {
  display: grid;
  gap: 0.5rem;
}
.datos p {
  margin: 0;
}
.acciones {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin-top: 0.5rem;
}
h2 {
  font-size: 1rem;
  color: var(--texto-suave);
  margin: 1.5rem 0 0.5rem;
}
.servicios {
  list-style: none;
  padding: 0;
  margin: 0;
  display: grid;
  gap: 0.5rem;
}
.servicios li {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
}
.servicios small {
  display: block;
  color: var(--texto-suave);
}
</style>
