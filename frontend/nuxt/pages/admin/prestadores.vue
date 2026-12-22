<script setup lang="ts">
definePageMeta({ middleware: ['auth', 'admin'] })

interface Prestador {
  id: string
  nombre: string
  tipo: string
  telefono: string | null
  email: string | null
  direccion: string | null
  localidad: string | null
  lat: number | null
  lng: number | null
  estado: string
  es_prueba?: boolean
  creado_en: string
}

const api = useApi()
const estado = ref<'pendiente' | 'aprobado' | 'rechazado' | 'suspendido'>('pendiente')
const lista = ref<Prestador[]>([])
const cargando = ref(false)
const error = ref('')

async function cargar() {
  cargando.value = true
  error.value = ''
  try {
    lista.value = await api.get<Prestador[]>(`/admin/prestadores?estado=${estado.value}`)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
  } finally {
    cargando.value = false
  }
}

async function cambiar(p: Prestador, accion: 'aprobar' | 'rechazar' | 'suspender') {
  error.value = ''
  try {
    await api.post(`/admin/prestadores/${p.id}/${accion}`)
    lista.value = lista.value.filter((x) => x.id !== p.id)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cambiar el estado'
  }
}

async function marcarPrueba(p: Prestador) {
  error.value = ''
  try {
    const r = await api.post<{ es_prueba: boolean }>(`/admin/prestadores/${p.id}/prueba`, { es_prueba: !p.es_prueba })
    p.es_prueba = r.es_prueba
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cambiar'
  }
}

useHead({ title: 'Negocios · Admin · Vete' })
onMounted(cargar)
watch(estado, cargar)
</script>

<template>
  <main class="pagina">
    <h1>Negocios</h1>
    <label class="campo">
      Ver
      <select v-model="estado">
        <option value="pendiente">Pendientes</option>
        <option value="aprobado">Aprobados</option>
        <option value="rechazado">Rechazados</option>
        <option value="suspendido">Suspendidos</option>
      </select>
    </label>
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-if="cargando" class="mensaje">Cargando…</p>
    <p v-else-if="!lista.length" class="mensaje">No hay nada en esta lista.</p>
    <article v-for="p in lista" :key="p.id" class="tarjeta item">
      <div class="titulo">
        <strong>{{ p.nombre }}</strong>
        <span v-if="p.es_prueba" class="etiqueta" data-estado="pendiente">De prueba</span>
      </div>
      <small>{{ p.tipo }} · {{ [p.direccion, p.localidad].filter(Boolean).join(', ') || 'Sin dirección' }}</small>
      <small>{{ [p.telefono, p.email].filter(Boolean).join(' · ') || 'Sin contacto' }}</small>
      <a
        v-if="p.lat !== null"
        :href="`https://www.openstreetmap.org/?mlat=${p.lat}&mlon=${p.lng}#map=17/${p.lat}/${p.lng}`"
        target="_blank"
        rel="noopener"
      >Ver en el mapa</a>
      <div class="acciones">
        <button v-if="p.estado !== 'aprobado'" class="boton" @click="cambiar(p, 'aprobar')">{{ p.estado === 'suspendido' ? 'Reactivar' : 'Aprobar' }}</button>
        <button v-if="p.estado === 'pendiente'" class="boton secundario" @click="cambiar(p, 'rechazar')">Rechazar</button>
        <button v-if="p.estado === 'aprobado'" class="boton secundario" @click="cambiar(p, 'suspender')">Suspender</button>
        <button class="boton secundario" @click="marcarPrueba(p)">{{ p.es_prueba ? 'Quitar marca de prueba' : 'Marcar de prueba' }}</button>
        <NuxtLink class="boton secundario" :to="`/negocio/${p.id}`">Ver panel</NuxtLink>
      </div>
    </article>
  </main>
</template>

<style scoped>
.item {
  display: grid;
  gap: 0.3rem;
  margin-top: 0.75rem;
}
.item small {
  color: var(--texto-suave);
}
.titulo {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex-wrap: wrap;
}
.acciones {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin-top: 0.5rem;
}
</style>
