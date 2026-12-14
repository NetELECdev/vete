<script setup lang="ts">
useHead({ title: 'Explorar · Vete' })

const api = useApi()
const route = useRoute()
const q = ref('')
const tipo = ref('')
const ubicacion = ref<{ lat: number; lng: number } | null>(null)
const items = ref<PrestadorPublico[]>([])
const pagina = ref(1)
const hayMas = ref(false)
const cargando = ref(false)
const ubicando = ref(false)
const error = ref('')
const vista = ref<'lista' | 'mapa'>('lista')

async function buscar(desdeCero = true) {
  if (desdeCero) pagina.value = 1
  cargando.value = true
  error.value = ''
  const p = new URLSearchParams({ pagina: String(pagina.value) })
  if (q.value.trim()) p.set('q', q.value.trim().slice(0, 60))
  if (tipo.value) p.set('tipo', tipo.value)
  if (ubicacion.value) {
    p.set('lat', String(ubicacion.value.lat))
    p.set('lng', String(ubicacion.value.lng))
  }
  try {
    const r = await api.get<{ items: PrestadorPublico[]; hay_mas: boolean }>(`/publico/prestadores?${p}`)
    items.value = desdeCero ? r.items : [...items.value, ...r.items]
    hayMas.value = r.hay_mas
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo buscar'
  } finally {
    cargando.value = false
  }
}

function verMas() {
  pagina.value++
  buscar(false)
}

function cercaMio() {
  if (ubicacion.value) {
    ubicacion.value = null
    buscar()
    return
  }
  if (!navigator.geolocation) {
    error.value = 'Este navegador no permite tomar la ubicación'
    return
  }
  ubicando.value = true
  navigator.geolocation.getCurrentPosition(
    (pos) => {
      ubicacion.value = {
        lat: Number(pos.coords.latitude.toFixed(4)),
        lng: Number(pos.coords.longitude.toFixed(4)),
      }
      ubicando.value = false
      buscar()
    },
    () => {
      ubicando.value = false
      error.value = 'No se pudo tomar tu ubicación. Revisá el permiso del navegador'
    },
    { timeout: 15000, maximumAge: 300000 },
  )
}

let espera: ReturnType<typeof setTimeout> | undefined
watch(q, () => {
  clearTimeout(espera)
  espera = setTimeout(() => buscar(), 400)
})
watch(tipo, () => buscar())

function tipoDeRuta() {
  const t = route.query.tipo
  return typeof t === 'string' && (t in TIPOS_PRESTADOR || t === 'cuidadores') ? t : ''
}

watch(() => route.query.tipo, () => (tipo.value = tipoDeRuta()))
onMounted(() => {
  const t = tipoDeRuta()
  if (t) tipo.value = t
  else buscar()
})
</script>

<template>
  <main class="pagina">
    <h1>Encontrá dónde atender a tu mascota</h1>
    <div class="tarjeta formulario">
      <label class="campo">
        Buscar por nombre o localidad
        <input v-model="q" type="search" maxlength="60" placeholder="Ej.: General Alvear" />
      </label>
      <div class="fila">
        <label class="campo">
          Tipo
          <select v-model="tipo">
            <option value="">Todos</option>
            <option value="cuidadores">Cuidadores (paseos y guarderías)</option>
            <option v-for="(t, clave) in TIPOS_PRESTADOR" :key="clave" :value="clave">{{ t }}</option>
          </select>
        </label>
        <button class="boton secundario cerca" type="button" :disabled="ubicando" @click="cercaMio">
          <Icono nombre="map-pin" /> {{ ubicando ? 'Buscando…' : ubicacion ? 'Quitar cercanía' : 'Cerca mío' }}
        </button>
      </div>
    </div>

    <p v-if="error" class="mensaje error">{{ error }}</p>

    <div class="vistas" role="tablist">
      <button role="tab" :aria-selected="vista === 'lista'" :class="{ activa: vista === 'lista' }" type="button" @click="vista = 'lista'">Lista</button>
      <button role="tab" :aria-selected="vista === 'mapa'" :class="{ activa: vista === 'mapa' }" type="button" @click="vista = 'mapa'">Mapa</button>
    </div>

    <MapaPrestadores v-if="vista === 'mapa'" :items="items" :centro="ubicacion" />

    <ul v-else class="resultados">
      <li v-for="p in items" :key="p.id">
        <NuxtLink :to="`/p/${p.id}`" class="tarjeta resultado">
          <div>
            <strong>{{ p.nombre }}</strong>
            <small>{{ TIPOS_PRESTADOR[p.tipo] ?? p.tipo }} · {{ [p.direccion, p.localidad].filter(Boolean).join(', ') }}</small>
            <small v-if="p.resenas" class="estrellas-item">
              <Estrellas :valor="p.resenas.promedio" /> {{ String(p.resenas.promedio).replace('.', ',') }} ({{ p.resenas.cantidad }})
            </small>
            <small v-if="p.responde_min != null" class="responde"><Icono nombre="clock" /> {{ textoRespuesta(p.responde_min) }}</small>
          </div>
          <span class="lado">
            <span v-if="p.distancia_km !== null && p.distancia_km !== undefined" class="distancia">
              {{ formatoDistancia(p.distancia_km) }}
            </span>
            <small v-if="p.llega" class="llega">Llega a tu zona</small>
            <small v-else-if="p.a_domicilio && !ubicacion" class="llega">A domicilio</small>
          </span>
        </NuxtLink>
      </li>
    </ul>

    <p v-if="cargando" class="mensaje">Buscando…</p>
    <p v-else-if="!items.length && !error" class="mensaje">No encontramos lugares con esa búsqueda.</p>
    <button v-if="hayMas && !cargando" class="boton secundario" type="button" @click="verMas">Ver más</button>

    <div class="sumate tarjeta">
      <span>¿Tenés una veterinaria, un pet shop u ofrecés servicios para mascotas?</span>
      <NuxtLink to="/negocio/nuevo">Sumá tu negocio</NuxtLink>
    </div>
  </main>
</template>

<style scoped>
.responde {
  color: var(--texto-suave);
}
.lado {
  display: grid;
  justify-items: end;
  gap: 0.2rem;
}
.llega {
  background: var(--chip-ok-bg);
  color: var(--chip-ok-texto);
  border-radius: 999px;
  padding: 0.05rem 0.5rem;
  white-space: nowrap;
}
.vistas {
  display: inline-flex;
  margin: 0.75rem 0;
  border: 1px solid var(--borde);
  border-radius: 999px;
  overflow: hidden;
}
.vistas button {
  font: inherit;
  border: none;
  background: var(--superficie);
  color: var(--texto-suave);
  padding: 0.35rem 1rem;
  cursor: pointer;
}
.vistas button.activa {
  background: var(--accion);
  color: var(--bg);
  font-weight: 600;
}
.formulario {
  grid-template-columns: minmax(0, 1fr);
}
.fila {
  grid-template-columns: minmax(0, 1fr) auto;
}
.campo input,
.campo select {
  min-width: 0;
  width: 100%;
}
.cerca {
  align-self: end;
}
.resultados {
  list-style: none;
  padding: 0;
  margin: 1rem 0;
  display: grid;
  gap: 0.6rem;
}
.resultado {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  color: inherit;
  text-decoration: none;
}
.resultado small {
  display: block;
  color: var(--texto-suave);
  margin-top: 0.2rem;
}
.distancia {
  white-space: nowrap;
  color: var(--accion);
  font-weight: 600;
  font-size: 0.9rem;
}
.sumate {
  margin-top: 2rem;
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  font-size: 0.9rem;
}
.sumate a {
  color: var(--accion);
  font-weight: 600;
}
</style>
