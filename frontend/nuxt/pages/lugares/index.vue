<script setup lang="ts">
useHead({
  title: 'Lugares pet friendly · Vete',
  meta: [{ name: 'description', content: 'Bares, alojamientos, plazas y playas que aceptan mascotas, recomendados por la comunidad de Vete.' }],
})

const api = useApi()
const route = useRoute()
const categoria = ref('')
const especie = ref('')
const q = ref('')
const km = ref(25)
const ubicacion = ref<{ lat: number; lng: number } | null>(null)
const ubicando = ref(false)
const vista = ref<'lista' | 'mapa'>('lista')
const lista = ref<Lugar[] | null>(null)
const error = ref('')
let espera: ReturnType<typeof setTimeout> | undefined

async function buscar() {
  error.value = ''
  const p = new URLSearchParams()
  if (categoria.value) p.set('categoria', categoria.value)
  if (especie.value) p.set('especie', especie.value)
  if (q.value.trim()) p.set('q', q.value.trim().slice(0, 60))
  if (ubicacion.value) {
    p.set('lat', String(ubicacion.value.lat))
    p.set('lng', String(ubicacion.value.lng))
    p.set('km', String(km.value))
  }
  try {
    lista.value = await api.get<Lugar[]>(`/publico/lugares?${p}`)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
    lista.value = []
  }
}

function cercaMio() {
  if (ubicacion.value) {
    ubicacion.value = null
    return
  }
  if (!navigator.geolocation) {
    error.value = 'Este navegador no permite tomar la ubicación'
    return
  }
  ubicando.value = true
  navigator.geolocation.getCurrentPosition(
    (pos) => {
      ubicando.value = false
      ubicacion.value = { lat: pos.coords.latitude, lng: pos.coords.longitude }
    },
    () => {
      ubicando.value = false
      error.value = 'No pudimos tomar tu ubicación. Revisá el permiso del navegador'
    },
    { enableHighAccuracy: false, timeout: 10000, maximumAge: 300000 },
  )
}

watch([categoria, especie, km, ubicacion], buscar)
watch(q, () => {
  clearTimeout(espera)
  espera = setTimeout(buscar, 400)
})
onMounted(() => {
  const c = route.query.categoria
  if (typeof c === 'string' && c in CATEGORIAS_LUGAR) categoria.value = c
  else buscar()
})
</script>

<template>
  <main class="pagina">
    <h1>Lugares pet friendly</h1>
    <p class="mensaje subtitulo">Lugares que aceptan mascotas, recomendados por la comunidad. Antes de ir, conviene confirmar con el lugar.</p>

    <div class="chips" role="tablist">
      <button type="button" :class="{ activa: !categoria }" @click="categoria = ''">Todos</button>
      <button v-for="(t, k) in CATEGORIAS_LUGAR" :key="k" type="button" :class="{ activa: categoria === k }" @click="categoria = k">
        <Icono :nombre="ICONO_LUGAR[k]" /> {{ t }}
      </button>
    </div>

    <div class="tarjeta filtros">
      <label class="campo buscar">
        Buscar
        <input v-model="q" type="search" maxlength="60" placeholder="Nombre o localidad" />
      </label>
      <label class="campo">
        Mascota
        <select v-model="especie">
          <option value="">Todas</option>
          <option v-for="(t, k) in ESPECIES_LUGAR" :key="k" :value="k">{{ t }}</option>
        </select>
      </label>
      <label v-if="ubicacion" class="campo">
        Distancia
        <select v-model.number="km">
          <option :value="5">Hasta 5 km</option>
          <option :value="25">Hasta 25 km</option>
          <option :value="100">Hasta 100 km</option>
          <option :value="500">Hasta 500 km</option>
        </select>
      </label>
      <button class="boton secundario" type="button" :disabled="ubicando" @click="cercaMio">
        <Icono nombre="map-pin" /> {{ ubicando ? 'Ubicando…' : ubicacion ? 'Quitar ubicación' : 'Cerca mío' }}
      </button>
      <div class="vista">
        <button type="button" :class="{ activa: vista === 'lista' }" @click="vista = 'lista'">Lista</button>
        <button type="button" :class="{ activa: vista === 'mapa' }" @click="vista = 'mapa'">Mapa</button>
      </div>
    </div>

    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-if="!lista" class="mensaje">Cargando…</p>
    <p v-else-if="!lista.length" class="mensaje">Todavía no hay lugares con esos filtros. ¿Conocés uno? Sumalo.</p>

    <ClientOnly v-if="vista === 'mapa' && lista?.length">
      <MapaLugares :items="lista" :centro="ubicacion" />
    </ClientOnly>
    <template v-else>
      <NuxtLink v-for="l in lista ?? []" :key="l.id" :to="`/lugares/${l.id}`" class="tarjeta item">
        <span class="icono" aria-hidden="true"><Icono :nombre="ICONO_LUGAR[l.categoria] ?? 'map-pin'" /></span>
        <span class="texto">
          <strong>{{ l.nombre }}</strong>
          <small>
            {{ CATEGORIAS_LUGAR[l.categoria] }} · {{ l.localidad }}<template v-if="l.distancia_km != null"> · a {{ String(l.distancia_km).replace('.', ',') }} km</template>
          </small>
          <small v-if="l.condiciones" class="suave">{{ l.condiciones }}</small>
          <small class="suave">
            {{ l.especies.map((e) => ESPECIES_LUGAR[e]).join(', ') }}
            <template v-if="l.confirman"> · <Icono nombre="thumb-up" /> {{ l.confirman }} lo confirma{{ l.confirman === 1 ? '' : 'n' }}</template>
            <template v-if="l.niegan"> · <Icono nombre="alert-triangle" /> {{ l.niegan }} dice{{ l.niegan === 1 ? '' : 'n' }} que ya no</template>
          </small>
          <small v-if="l.es_prueba" class="suave">Lugar de prueba</small>
        </span>
      </NuxtLink>
    </template>

    <NuxtLink class="boton sumar" to="/lugares/proponer">＋ Sumar un lugar</NuxtLink>
  </main>
</template>

<style scoped>
.subtitulo,
.suave {
  color: var(--texto-suave);
}
.chips {
  display: flex;
  gap: 0.4rem;
  overflow-x: auto;
  scrollbar-width: none;
  padding: 0.75rem 0;
}
.chips button {
  flex-shrink: 0;
  font: inherit;
  font-size: 0.85rem;
  padding: 0.4rem 0.8rem;
  border-radius: 999px;
  border: 1px solid var(--borde);
  background: var(--superficie);
  color: var(--texto);
  cursor: pointer;
}
.chips button.activa {
  background: var(--accion);
  border-color: var(--accion);
  color: var(--accion-texto);
}
.filtros {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
  align-items: end;
  margin-bottom: 1rem;
}
.buscar {
  flex: 1 1 100%;
}
.buscar input {
  min-width: 0;
}
.vista {
  display: flex;
  margin-left: auto;
  border: 1px solid var(--borde);
  border-radius: var(--radio-control);
  overflow: hidden;
}
.vista button {
  font: inherit;
  padding: 0.5rem 0.75rem;
  border: none;
  background: transparent;
  color: var(--texto);
  cursor: pointer;
}
.vista button.activa {
  background: var(--accion);
  color: var(--accion-texto);
}
.item {
  display: grid;
  grid-template-columns: 56px 1fr;
  gap: 0.75rem;
  margin-bottom: 0.75rem;
  color: inherit;
  text-decoration: none;
}
.icono {
  display: grid;
  place-items: center;
  width: 56px;
  height: 56px;
  border-radius: 50%;
  font-size: 1.6rem;
  background: var(--acento-suave);
}
.texto {
  display: grid;
  gap: 0.2rem;
}
.sumar {
  display: block;
  margin-top: 1rem;
}
</style>
