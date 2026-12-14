<script setup lang="ts">
useHead({
  title: 'Adoptar · Vete',
  meta: [{ name: 'description', content: 'Perros, gatos y otras mascotas de refugios que buscan familia.' }],
})

const api = useApi()
const route = useRoute()
const especie = ref('')
const tamano = ref('')
const sexo = ref('')
const lista = ref<Adopcion[] | null>(null)
const error = ref('')
const refugio = computed(() => (esUuid(route.query.refugio) ? String(route.query.refugio) : ''))

async function buscar() {
  error.value = ''
  const params = new URLSearchParams()
  if (especie.value) params.set('especie', especie.value)
  if (tamano.value) params.set('tamano', tamano.value)
  if (sexo.value) params.set('sexo', sexo.value)
  if (refugio.value) params.set('prestador_id', refugio.value)
  try {
    lista.value = await api.get<Adopcion[]>(`/publico/adopciones?${params}`)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo buscar'
    lista.value = []
  }
}

watch([especie, tamano, sexo, refugio], buscar)
onMounted(buscar)
</script>

<template>
  <main class="pagina">
    <h1>Adoptar</h1>
    <p class="mensaje subtitulo">Mascotas de refugios que buscan familia. Mandá una solicitud y el refugio se comunica con vos.</p>

    <div class="tarjeta fila filtros">
      <label class="campo">
        Especie
        <select v-model="especie">
          <option value="">Todas</option>
          <option v-for="(t, k) in ESPECIES" :key="k" :value="k">{{ t }}</option>
        </select>
      </label>
      <label class="campo">
        Tamaño
        <select v-model="tamano">
          <option value="">Todos</option>
          <option v-for="(t, k) in TAMANO_UNO" :key="k" :value="k">{{ t }}</option>
        </select>
      </label>
      <label class="campo">
        Sexo
        <select v-model="sexo">
          <option value="">Todos</option>
          <option value="macho">Macho</option>
          <option value="hembra">Hembra</option>
        </select>
      </label>
    </div>
    <p v-if="refugio" class="mensaje">
      Mostrando un solo refugio. <NuxtLink to="/adopciones">Ver todos</NuxtLink>
    </p>

    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-if="!lista" class="mensaje">Cargando…</p>
    <p v-else-if="!lista.length" class="mensaje">No hay mascotas en adopción con esos filtros por ahora.</p>

    <div class="grilla">
      <NuxtLink v-for="a in lista ?? []" :key="a.id" :to="`/adopciones/${a.id}`" class="tarjeta ficha">
        <img v-if="a.fotos[0]" :src="a.fotos[0]" :alt="a.nombre" loading="lazy" />
        <span v-else class="sin-foto" aria-hidden="true"><Icono :nombre="ICONO_ESPECIE[a.especie] ?? 'paw'" /></span>
        <span class="texto">
          <strong>{{ a.nombre }}</strong>
          <small>{{ resumenAdopcion(a) }}</small>
          <small>{{ a.refugio?.nombre }}<template v-if="a.refugio?.localidad"> · {{ a.refugio.localidad }}</template></small>
          <span v-if="a.estado === 'reservada'" class="etiqueta" data-estado="pendiente">Reservada</span>
          <span v-if="a.refugio?.es_prueba" class="etiqueta" data-estado="pendiente">De prueba</span>
        </span>
      </NuxtLink>
    </div>
  </main>
</template>

<style scoped>
.subtitulo {
  color: var(--texto-suave);
}
.filtros {
  flex-wrap: wrap;
}
.grilla {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(190px, 1fr));
  gap: 0.75rem;
}
.ficha {
  display: grid;
  gap: 0.5rem;
  padding: 0;
  overflow: hidden;
  color: inherit;
  text-decoration: none;
}
.ficha img,
.sin-foto {
  width: 100%;
  aspect-ratio: 4 / 3;
  object-fit: cover;
  background: var(--acento-suave);
}
.sin-foto {
  display: grid;
  place-items: center;
  font-size: 3rem;
}
.texto {
  display: grid;
  gap: 0.2rem;
  padding: 0 0.75rem 0.75rem;
}
.texto small {
  color: var(--texto-suave);
}
.texto .etiqueta {
  justify-self: start;
}
</style>
