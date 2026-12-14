<script setup lang="ts">
const route = useRoute()
const api = useApi()
const sesion = useSesion()
const c = ref<Contenido | null>(null)
const error = ref('')
const conSesion = ref(false)
const hechas = ref<Record<string, string>>({})
const ocupado = ref<string | null>(null)

useHead(() => ({ title: c.value ? `${c.value.titulo} · Vete` : 'Aprender · Vete' }))

const avance = computed(() => {
  const total = c.value?.lecciones?.length ?? 0
  const n = (c.value?.lecciones ?? []).filter((l) => l.id && hechas.value[l.id]).length
  return { n, total, pct: total ? Math.round((n / total) * 100) : 0 }
})

async function cargar() {
  const id = route.params.id
  if (!esUuid(id)) {
    error.value = 'No encontramos ese contenido'
    return
  }
  try {
    c.value = await api.get<Contenido>(`/publico/contenidos/${id}`)
    if (c.value.tipo === 'programa' && conSesion.value) {
      hechas.value = await api.get<Record<string, string>>(`/programas/${c.value.id}/progreso`).catch(() => ({}))
    }
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
  }
}

async function alternar(l: LeccionPrograma) {
  if (!c.value || !l.id) return
  ocupado.value = l.id
  try {
    const ruta = `/programas/${c.value.id}/lecciones/${l.id}/hecha`
    hechas.value = hechas.value[l.id]
      ? await api.pedir<Record<string, string>>(ruta, { method: 'DELETE' })
      : await api.post<Record<string, string>>(ruta)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo guardar'
  } finally {
    ocupado.value = null
  }
}

onMounted(() => {
  conSesion.value = !!sesion.leer()
  cargar()
})
</script>

<template>
  <main class="pagina">
    <NuxtLink to="/aprender" class="volver">← Aprender</NuxtLink>
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-if="!c && !error" class="mensaje">Cargando…</p>
    <article v-if="c" class="articulo">
      <p v-if="c.es_prueba" class="tarjeta aviso-prueba">Contenido de prueba: falta que lo revise un profesional antes de publicarse de verdad.</p>
      <img v-if="c.foto" :src="c.foto" alt="" class="portada" />
      <p class="meta">
        <Icono :nombre="ICONO_CONTENIDO[c.tipo]" /> {{ TIPOS_CONTENIDO[c.tipo] }} · {{ TEMAS[c.tema] ?? c.tema }}
        <template v-if="c.especies.length"> · {{ c.especies.map((e) => ESPECIES[e] ?? e).join(', ') }}</template>
      </p>
      <h1>{{ c.titulo }}</h1>
      <p class="autor">
        Por
        <NuxtLink v-if="c.autor" :to="`/p/${c.autor.id}`">{{ c.autor.nombre }}</NuxtLink>
        <template v-else>Vete</template>
        <template v-if="c.publicado_en"> · {{ fechaCorta(c.publicado_en) }}</template>
      </p>
      <p v-if="c.resumen" class="bajada">{{ c.resumen }}</p>
      <div v-if="c.cuerpo" class="cuerpo">{{ c.cuerpo }}</div>

      <section v-if="c.tipo === 'programa'" class="programa">
        <h2>Lecciones</h2>
        <div v-if="conSesion && avance.total" class="avance">
          <span class="barra"><span :style="{ width: `${avance.pct}%` }" /></span>
          <small>{{ avance.n }} de {{ avance.total }} hechas</small>
        </div>
        <p v-else-if="!conSesion" class="mensaje">
          <NuxtLink :to="{ path: '/ingresar', query: { volver: route.fullPath } }">Ingresá</NuxtLink> para ir marcando tu avance.
        </p>
        <div v-for="l in c.lecciones" :key="l.id" class="tarjeta leccion" :class="{ hecha: l.id && hechas[l.id] }">
          <header>
            <strong>{{ l.orden }}. {{ l.titulo }}</strong>
            <small v-if="l.minutos">{{ l.minutos }} min</small>
          </header>
          <p v-if="l.cuerpo" class="cuerpo">{{ l.cuerpo }}</p>
          <label v-if="conSesion" class="check">
            <input type="checkbox" :checked="!!(l.id && hechas[l.id])" :disabled="ocupado === l.id" @change="alternar(l)" />
            La practicamos
          </label>
        </div>
      </section>

      <p class="aviso">La información de Vete es general y no reemplaza la consulta con tu veterinaria.</p>
    </article>
  </main>
</template>

<style scoped>
.volver,
.autor a,
.mensaje a {
  color: var(--accion);
}
.articulo {
  display: grid;
  gap: 0.6rem;
}
.aviso-prueba {
  background: var(--chip-pendiente-bg);
  color: var(--chip-pendiente-texto);
}
.portada {
  width: 100%;
  max-height: 380px;
  object-fit: cover;
  border-radius: 12px;
}
.meta,
.autor,
.aviso {
  color: var(--texto-suave);
  margin: 0;
  font-size: 0.9rem;
}
h1 {
  margin: 0;
}
.bajada {
  font-size: 1.1rem;
  margin: 0;
}
.cuerpo {
  white-space: pre-line;
  line-height: 1.6;
}
.programa {
  display: grid;
  gap: 0.6rem;
}
h2 {
  font-size: 1.1rem;
  margin: 0.5rem 0 0;
}
.avance {
  display: grid;
  gap: 0.25rem;
}
.avance small {
  color: var(--texto-suave);
}
.barra {
  display: block;
  height: 10px;
  border-radius: 999px;
  background: var(--borde);
  overflow: hidden;
}
.barra span {
  display: block;
  height: 100%;
  background: var(--acento);
}
.leccion {
  display: grid;
  gap: 0.35rem;
}
.leccion.hecha {
  border-left: 4px solid var(--acento);
}
.leccion header {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
}
.leccion header small {
  color: var(--texto-suave);
}
.leccion .cuerpo {
  margin: 0;
}
.check {
  display: flex;
  gap: 0.4rem;
  align-items: center;
}
</style>
