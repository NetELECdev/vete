<script setup lang="ts">
useHead({
  title: 'Campañas solidarias · Vete',
  meta: [{ name: 'description', content: 'Colectas, voluntariado y jornadas de castración y vacunación de refugios y veterinarias.' }],
})

const api = useApi()
const route = useRoute()
const tipo = ref('')
const lista = ref<Campana[] | null>(null)
const error = ref('')
const organiza = computed(() => (esUuid(route.query.de) ? String(route.query.de) : ''))

async function buscar() {
  error.value = ''
  const params = new URLSearchParams()
  if (tipo.value) params.set('tipo', tipo.value)
  if (organiza.value) params.set('prestador_id', organiza.value)
  try {
    lista.value = await api.get<Campana[]>(`/publico/campanas?${params}`)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo buscar'
    lista.value = []
  }
}

watch([tipo, organiza], buscar)
onMounted(buscar)
</script>

<template>
  <main class="pagina">
    <h1>Campañas</h1>
    <p class="mensaje subtitulo">
      Colectas, voluntariado y jornadas de refugios y veterinarias. También podés <NuxtLink to="/adopciones">adoptar</NuxtLink>.
    </p>

    <div class="tipos">
      <button type="button" :class="{ activa: !tipo }" @click="tipo = ''">Todas</button>
      <button v-for="(t, k) in TIPOS_CAMPANA" :key="k" type="button" :class="{ activa: tipo === k }" @click="tipo = k">
        <Icono :nombre="ICONO_CAMPANA[k]" /> {{ t }}
      </button>
    </div>
    <p v-if="organiza" class="mensaje">Mostrando un solo organizador. <NuxtLink to="/campanas">Ver todas</NuxtLink></p>

    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-if="!lista" class="mensaje">Cargando…</p>
    <p v-else-if="!lista.length" class="mensaje">No hay campañas activas con ese filtro.</p>

    <NuxtLink v-for="c in lista ?? []" :key="c.id" :to="`/campanas/${c.id}`" class="tarjeta campana">
      <img v-if="c.foto" :src="c.foto" alt="" loading="lazy" />
      <span v-else class="icono" aria-hidden="true"><Icono :nombre="ICONO_CAMPANA[c.tipo]" /></span>
      <span class="texto">
        <strong>{{ c.titulo }}</strong>
        <small>
          {{ TIPOS_CAMPANA[c.tipo] }} · {{ c.organiza?.nombre }}<template v-if="c.hasta"> · hasta el {{ fechaCorta(c.hasta) }}</template>
        </small>
        <span v-if="avanceCampana(c) !== null" class="barra" :aria-label="`${avanceCampana(c)}% de la meta`">
          <span :style="{ width: `${avanceCampana(c)}%` }" />
        </span>
        <small v-if="c.meta_monto">{{ formatoPrecio(c.recaudado) }} de {{ formatoPrecio(c.meta_monto) }}</small>
        <span v-if="c.organiza?.es_prueba" class="etiqueta" data-estado="pendiente">De prueba</span>
      </span>
    </NuxtLink>
  </main>
</template>

<style scoped>
.subtitulo {
  color: var(--texto-suave);
}
.subtitulo a {
  color: var(--accion);
}
.tipos {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
}
.tipos button {
  border: 1px solid var(--borde);
  background: var(--superficie);
  color: var(--texto);
  padding: 0.3rem 0.75rem;
  border-radius: 999px;
  cursor: pointer;
  font: inherit;
  font-size: 0.9rem;
}
.tipos button.activa {
  background: var(--accion);
  color: var(--accion-texto);
}
.campana {
  display: grid;
  grid-template-columns: 96px 1fr;
  gap: 0.75rem;
  color: inherit;
  text-decoration: none;
  align-items: start;
}
.campana img,
.icono {
  width: 96px;
  height: 96px;
  object-fit: cover;
  border-radius: var(--radio-control);
  background: var(--acento-suave);
}
.icono {
  display: grid;
  place-items: center;
  font-size: 2.5rem;
}
.texto {
  display: grid;
  gap: 0.25rem;
}
.texto small {
  color: var(--texto-suave);
}
.texto .etiqueta {
  justify-self: start;
}
.barra {
  display: block;
  height: 8px;
  border-radius: 999px;
  background: var(--borde);
  overflow: hidden;
}
.barra span {
  display: block;
  height: 100%;
  background: var(--acento);
}
</style>
