<script setup lang="ts">
useHead({
  title: 'Perdidas y encontradas · Vete',
  meta: [{ name: 'description', content: 'Avisos de mascotas perdidas y encontradas cerca tuyo. Publicá un aviso gratis.' }],
})

const api = useApi()
const route = useRoute()
const tipo = ref<'perdida' | 'encontrada' | ''>('')
const especie = ref('')
const km = ref(10)
const ubicacion = ref<{ lat: number; lng: number } | null>(null)
const ubicando = ref(false)
const vista = ref<'lista' | 'mapa'>('lista')
const lista = ref<AvisoPerdida[] | null>(null)
const error = ref('')

async function buscar() {
  error.value = ''
  const p = new URLSearchParams()
  if (tipo.value) p.set('tipo', tipo.value)
  if (especie.value) p.set('especie', especie.value)
  if (ubicacion.value) {
    p.set('lat', String(ubicacion.value.lat))
    p.set('lng', String(ubicacion.value.lng))
    p.set('km', String(km.value))
  }
  try {
    lista.value = await api.get<AvisoPerdida[]>(`/publico/perdidas?${p}`)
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

watch([tipo, especie, km, ubicacion], buscar)
onMounted(() => {
  const t = route.query.tipo
  if (t === 'perdida' || t === 'encontrada') tipo.value = t
  else buscar()
})
</script>

<template>
  <main class="pagina">
    <h1>Perdidas y encontradas</h1>
    <p class="mensaje subtitulo">Si se perdió tu mascota o encontraste una, publicá un aviso gratis. Así la gente de la zona puede ayudar.</p>

    <div class="acciones">
      <NuxtLink class="boton" to="/perdidas/publicar?tipo=perdida">Se perdió mi mascota</NuxtLink>
      <NuxtLink class="boton destacado" to="/perdidas/publicar?tipo=encontrada">Encontré una mascota</NuxtLink>
    </div>

    <div class="pestanias" role="tablist">
      <button v-for="(t, k) in { '': 'Todos', perdida: 'Perdidas', encontrada: 'Encontradas' }" :key="k" type="button" role="tab" :aria-selected="tipo === k" :class="{ activa: tipo === k }" @click="tipo = k as typeof tipo">
        {{ t }}
      </button>
    </div>

    <div class="tarjeta filtros">
      <label class="campo">
        Especie
        <select v-model="especie">
          <option value="">Todas</option>
          <option v-for="(t, k) in ESPECIES" :key="k" :value="k">{{ t }}</option>
        </select>
      </label>
      <label v-if="ubicacion" class="campo">
        Distancia
        <select v-model.number="km">
          <option :value="2">Hasta 2 km</option>
          <option :value="5">Hasta 5 km</option>
          <option :value="10">Hasta 10 km</option>
          <option :value="25">Hasta 25 km</option>
          <option :value="100">Hasta 100 km</option>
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
    <p v-else-if="!lista.length" class="mensaje">No hay avisos activos con esos filtros.</p>

    <ClientOnly v-if="vista === 'mapa' && lista?.length">
      <MapaPerdidas :items="lista" :centro="ubicacion" />
    </ClientOnly>

    <template v-else>
      <NuxtLink v-for="a in lista ?? []" :key="a.id" :to="`/perdidas/${a.id}`" class="tarjeta item">
        <img v-if="a.fotos[0]" :src="a.fotos[0]" alt="" loading="lazy" />
        <span v-else class="icono" aria-hidden="true"><Icono :nombre="ICONO_ESPECIE[a.especie] ?? 'paw'" /></span>
        <span class="texto">
          <span class="etiqueta" :data-tipo="a.tipo">{{ TIPOS_AVISO[a.tipo] }}</span>
          <strong>{{ tituloAviso(a) }}</strong>
          <small>{{ a.zona }} · {{ fechaAviso(a.ocurrido_el) }}<template v-if="a.distancia_km != null"> · a {{ String(a.distancia_km).replace('.', ',') }} km</template></small>
          <small v-if="a.color || a.tamano" class="suave">{{ [a.color, a.tamano ? TAMANOS_AVISO[a.tamano] : ''].filter(Boolean).join(' · ') }}</small>
          <small v-if="a.es_prueba" class="suave">Aviso de prueba</small>
        </span>
      </NuxtLink>
    </template>
    <p class="mensaje nota">Los avisos se ven hasta 4 meses o hasta que quien los publicó los marque como resueltos.</p>
  </main>
</template>

<style scoped>
.subtitulo,
.nota,
.suave {
  color: var(--texto-suave);
}
.nota {
  margin-top: 1rem;
  font-size: 0.85rem;
}
.acciones {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.5rem;
  margin: 1rem 0;
}
.pestanias {
  display: flex;
  gap: 0.25rem;
  margin-bottom: 0.75rem;
  border-bottom: 1px solid var(--borde);
}
.pestanias button {
  font: inherit;
  padding: 0.5rem 0.75rem;
  background: none;
  border: none;
  border-bottom: 2px solid transparent;
  color: var(--texto-suave);
  cursor: pointer;
}
.pestanias button.activa {
  color: var(--accion);
  font-weight: 600;
  border-bottom-color: var(--accion);
}
.filtros {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
  align-items: end;
  margin-bottom: 1rem;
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
  grid-template-columns: 80px 1fr;
  gap: 0.75rem;
  margin-bottom: 0.75rem;
  color: inherit;
  text-decoration: none;
}
.item img,
.icono {
  width: 80px;
  height: 80px;
  border-radius: var(--radio-control);
  object-fit: cover;
}
.icono {
  display: grid;
  place-items: center;
  font-size: 2.2rem;
  background: var(--acento-suave);
}
.texto {
  display: grid;
  gap: 0.2rem;
  align-content: start;
}
.etiqueta {
  justify-self: start;
}
.etiqueta[data-tipo='perdida'] {
  background: var(--chip-mal-bg);
  color: var(--chip-mal-texto);
}
</style>
