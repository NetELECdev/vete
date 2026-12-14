<script setup lang="ts">
useHead({
  title: 'Aprender · Vete',
  meta: [{ name: 'description', content: 'Consejos, novedades y programas de adiestramiento de veterinarias, adiestradores y refugios.' }],
})

const api = useApi()
const route = useRoute()
const tipo = ref('')
const tema = ref('')
const especie = ref('')
const lista = ref<Contenido[] | null>(null)
const error = ref('')
const autor = computed(() => (esUuid(route.query.de) ? String(route.query.de) : ''))

async function buscar() {
  error.value = ''
  const params = new URLSearchParams()
  if (tipo.value) params.set('tipo', tipo.value)
  if (tema.value) params.set('tema', tema.value)
  if (especie.value) params.set('especie', especie.value)
  if (autor.value) params.set('prestador_id', autor.value)
  try {
    lista.value = await api.get<Contenido[]>(`/publico/contenidos?${params}`)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
    lista.value = []
  }
}

watch([tipo, tema, especie, autor], buscar)
onMounted(() => {
  const t = route.query.tipo
  if (typeof t === 'string' && t in TIPOS_CONTENIDO) tipo.value = t
  else buscar()
})
</script>

<template>
  <main class="pagina">
    <h1>Aprender</h1>
    <p class="mensaje subtitulo">Consejos, novedades y programas de adiestramiento paso a paso. No reemplazan la consulta veterinaria.</p>

    <NuxtLink to="/guias" class="tarjeta urgencia">
      <Icono nombre="first-aid-kit" tam="28" /> <span><strong>Primeros auxilios</strong><small>Qué hacer ante una urgencia mientras llegás a la veterinaria.</small></span>
    </NuxtLink>
    <NuxtLink to="/asistente" class="tarjeta urgencia asistente">
      <Icono nombre="message-circle" tam="28" /> <span><strong>Asistente de cuidados</strong><small>Preguntá sobre alimentación, paseos, comportamiento y cuidados del día a día.</small></span>
    </NuxtLink>

    <div class="tarjeta fila filtros">
      <label class="campo">
        Qué
        <select v-model="tipo">
          <option value="">Todo</option>
          <option v-for="(t, k) in TIPOS_CONTENIDO" :key="k" :value="k">{{ t }}s</option>
        </select>
      </label>
      <label class="campo">
        Tema
        <select v-model="tema">
          <option value="">Todos</option>
          <option v-for="(t, k) in TEMAS" :key="k" :value="k">{{ t }}</option>
        </select>
      </label>
      <label class="campo">
        Para
        <select v-model="especie">
          <option value="">Todas</option>
          <option v-for="(t, k) in ESPECIES" :key="k" :value="k">{{ t }}</option>
        </select>
      </label>
    </div>
    <p v-if="autor" class="mensaje">Mostrando un solo autor. <NuxtLink to="/aprender">Ver todo</NuxtLink></p>

    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-if="!lista" class="mensaje">Cargando…</p>
    <p v-else-if="!lista.length" class="mensaje">Todavía no hay contenidos con esos filtros.</p>

    <NuxtLink v-for="c in lista ?? []" :key="c.id" :to="`/aprender/${c.id}`" class="tarjeta item">
      <img v-if="c.foto" :src="c.foto" alt="" loading="lazy" />
      <span v-else class="icono" aria-hidden="true"><Icono :nombre="ICONO_CONTENIDO[c.tipo]" /></span>
      <span class="texto">
        <strong>{{ c.titulo }}</strong>
        <small>
          {{ TIPOS_CONTENIDO[c.tipo] }} · {{ TEMAS[c.tema] ?? c.tema }} · {{ autorContenido(c) }}
          <template v-if="c.tipo === 'programa'"> · {{ c.lecciones_total }} lecciones</template>
        </small>
        <small v-if="c.resumen" class="resumen">{{ c.resumen }}</small>
      </span>
    </NuxtLink>
  </main>
</template>

<style scoped>
.subtitulo {
  color: var(--texto-suave);
}
.urgencia {
  display: flex;
  gap: 0.75rem;
  align-items: center;
  font-size: 1.6rem;
  color: inherit;
  text-decoration: none;
  border-left: 4px solid var(--peligro);
}
.asistente {
  border-left-color: var(--acento);
}
.urgencia span {
  display: grid;
  font-size: 1rem;
}
.urgencia small {
  color: var(--texto-suave);
}
.filtros {
  flex-wrap: wrap;
}
.item {
  display: grid;
  grid-template-columns: 80px 1fr;
  gap: 0.75rem;
  color: inherit;
  text-decoration: none;
  align-items: start;
}
.item img,
.icono {
  width: 80px;
  height: 80px;
  object-fit: cover;
  border-radius: var(--radio-control);
  background: var(--acento-suave);
}
.icono {
  display: grid;
  place-items: center;
  font-size: 2rem;
}
.texto {
  display: grid;
  gap: 0.2rem;
}
.texto small {
  color: var(--texto-suave);
}
.resumen {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.mensaje a {
  color: var(--accion);
}
</style>
