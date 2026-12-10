<script setup lang="ts">
definePageMeta({ middleware: 'auth' })

const api = useApi()
const datos = reactive({
  tipo: 'veterinaria',
  nombre: '',
  telefono: '',
  email: '',
  direccion: '',
  localidad: '',
  provincia: 'Mendoza',
  descripcion: '',
  lat: null as number | null,
  lng: null as number | null,
})
const cargando = ref(false)
const ubicando = ref(false)
const error = ref('')

function usarMiUbicacion() {
  if (!navigator.geolocation) {
    error.value = 'Este navegador no permite tomar la ubicación'
    return
  }
  ubicando.value = true
  navigator.geolocation.getCurrentPosition(
    (pos) => {
      datos.lat = Number(pos.coords.latitude.toFixed(6))
      datos.lng = Number(pos.coords.longitude.toFixed(6))
      ubicando.value = false
    },
    () => {
      error.value = 'No se pudo tomar la ubicación. Revisá el permiso del navegador'
      ubicando.value = false
    },
    { enableHighAccuracy: true, timeout: 15000 },
  )
}

async function guardar() {
  error.value = ''
  cargando.value = true
  try {
    const cuerpo = Object.fromEntries(
      Object.entries(datos).map(([k, v]) => [k, typeof v === 'string' && v.trim() === '' ? null : v]),
    )
    await api.post('/prestadores', cuerpo)
    await api.cargarYo()
    await navigateTo('/inicio', { replace: true })
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo guardar'
  } finally {
    cargando.value = false
  }
}
</script>

<template>
  <main class="pagina">
    <h1>Alta de clínica</h1>
    <form class="tarjeta formulario" @submit.prevent="guardar">
      <label class="campo">
        Nombre de la clínica
        <input v-model="datos.nombre" required minlength="2" maxlength="120" />
      </label>
      <div class="fila">
        <label class="campo">
          Teléfono
          <input v-model="datos.telefono" type="tel" autocomplete="tel" />
        </label>
        <label class="campo">
          Email
          <input v-model="datos.email" type="email" />
        </label>
      </div>
      <label class="campo">
        Dirección
        <input v-model="datos.direccion" autocomplete="street-address" />
      </label>
      <div class="fila">
        <label class="campo">
          Localidad
          <input v-model="datos.localidad" />
        </label>
        <label class="campo">
          Provincia
          <input v-model="datos.provincia" />
        </label>
      </div>
      <div class="ubicacion">
        <button class="boton secundario" type="button" :disabled="ubicando" @click="usarMiUbicacion">
          {{ ubicando ? 'Buscando…' : 'Usar mi ubicación actual' }}
        </button>
        <small v-if="datos.lat !== null">Ubicación tomada: {{ datos.lat }}, {{ datos.lng }}</small>
        <small v-else>Hacelo desde la clínica para que aparezca bien en el mapa.</small>
      </div>
      <label class="campo">
        Descripción (opcional)
        <textarea v-model="datos.descripcion" rows="3" maxlength="1000" />
      </label>
      <p v-if="error" class="mensaje error">{{ error }}</p>
      <button class="boton" :disabled="cargando">{{ cargando ? 'Guardando…' : 'Enviar para aprobación' }}</button>
      <NuxtLink class="boton secundario" to="/inicio">Cancelar</NuxtLink>
    </form>
  </main>
</template>

<style scoped>
.ubicacion {
  display: grid;
  gap: 0.35rem;
}
.ubicacion small {
  color: var(--texto-suave);
}
</style>
