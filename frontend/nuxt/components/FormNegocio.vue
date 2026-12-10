<script setup lang="ts">
const props = defineProps<{ inicial?: Partial<DatosNegocio>; textoBoton: string; cargando?: boolean }>()
const emit = defineEmits<{ guardar: [datos: DatosNegocio] }>()

const datos = reactive<DatosNegocio>({
  tipo: 'veterinaria',
  nombre: '',
  telefono: null,
  email: null,
  direccion: null,
  localidad: null,
  provincia: 'Mendoza',
  descripcion: null,
  lat: null,
  lng: null,
  ...props.inicial,
})
const ubicando = ref(false)
const error = ref('')

function usarMiUbicacion() {
  error.value = ''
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

function quitarUbicacion() {
  datos.lat = null
  datos.lng = null
}

function enviar() {
  const limpio = Object.fromEntries(
    Object.entries(datos).map(([k, v]) => [k, typeof v === 'string' && v.trim() === '' ? null : v]),
  ) as unknown as DatosNegocio
  emit('guardar', limpio)
}
</script>

<template>
  <form class="tarjeta formulario" @submit.prevent="enviar">
    <label class="campo">
      ¿Qué ofrecés?
      <select v-model="datos.tipo">
        <option v-for="(t, clave) in TIPOS_PRESTADOR" :key="clave" :value="clave">{{ t }}</option>
      </select>
    </label>
    <label class="campo">
      Nombre del negocio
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
        {{ ubicando ? 'Buscando…' : datos.lat !== null ? 'Volver a tomar la ubicación' : 'Usar mi ubicación actual' }}
      </button>
      <small v-if="datos.lat !== null">
        Ubicación: {{ datos.lat }}, {{ datos.lng }} ·
        <button class="enlace" type="button" @click="quitarUbicacion">quitar</button>
      </small>
      <small v-else>Hacelo desde el local para que aparezca bien en el mapa. Si atendés a domicilio, podés dejarlo vacío.</small>
    </div>
    <label class="campo">
      Descripción (opcional)
      <textarea v-model="datos.descripcion" rows="3" maxlength="1000" />
    </label>
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <slot name="mensajes" />
    <button class="boton" :disabled="cargando">{{ cargando ? 'Guardando…' : textoBoton }}</button>
    <slot />
  </form>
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
