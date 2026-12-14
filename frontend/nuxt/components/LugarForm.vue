<script setup lang="ts">
const props = defineProps<{ inicial?: Partial<DatosLugar>; guardando: boolean; error: string; textoBoton: string }>()
const emit = defineEmits<{ guardar: [DatosLugar]; cancelar: [] }>()

const f = reactive<DatosLugar>({ ...lugarVacio(), ...(props.inicial ?? {}) })
for (const k of ['descripcion', 'condiciones', 'direccion', 'provincia', 'web', 'instagram', 'telefono'] as const) f[k] = f[k] ?? ''
const punto = ref<{ lat: number; lng: number } | null>(f.lat != null && f.lng != null ? { lat: f.lat, lng: f.lng } : null)
const ubicando = ref(false)
const errorLocal = ref('')

function alternarEspecie(e: string) {
  f.especies = f.especies.includes(e) ? f.especies.filter((x) => x !== e) : [...f.especies, e]
}

function miUbicacion() {
  if (!navigator.geolocation) {
    errorLocal.value = 'Este navegador no permite tomar la ubicación'
    return
  }
  ubicando.value = true
  navigator.geolocation.getCurrentPosition(
    (pos) => {
      ubicando.value = false
      punto.value = { lat: pos.coords.latitude, lng: pos.coords.longitude }
    },
    () => {
      ubicando.value = false
      errorLocal.value = 'No pudimos tomar tu ubicación. Marcá el lugar tocando el mapa'
    },
    { enableHighAccuracy: true, timeout: 10000 },
  )
}

function enviar() {
  errorLocal.value = ''
  if (!f.especies.length) {
    errorLocal.value = 'Elegí al menos un tipo de mascota'
    return
  }
  const vacio = (v: string | null) => (v ?? '').trim() || null
  emit('guardar', {
    ...f,
    descripcion: vacio(f.descripcion),
    condiciones: vacio(f.condiciones),
    direccion: vacio(f.direccion),
    provincia: vacio(f.provincia),
    web: vacio(f.web),
    instagram: vacio(f.instagram),
    telefono: vacio(f.telefono),
    lat: punto.value?.lat ?? null,
    lng: punto.value?.lng ?? null,
  })
}
</script>

<template>
  <form class="formulario" @submit.prevent="enviar">
    <label class="campo">
      Nombre del lugar
      <input v-model="f.nombre" maxlength="80" required />
    </label>
    <label class="campo">
      Tipo de lugar
      <select v-model="f.categoria">
        <option v-for="(t, k) in CATEGORIAS_LUGAR" :key="k" :value="k">{{ t }}</option>
      </select>
    </label>
    <fieldset class="campo especies">
      <legend>Aceptan</legend>
      <label v-for="(t, k) in ESPECIES_LUGAR" :key="k"><input type="checkbox" :checked="f.especies.includes(k)" @change="alternarEspecie(k)" /> {{ t }}</label>
    </fieldset>
    <label class="campo">
      Condiciones
      <input v-model="f.condiciones" maxlength="300" placeholder="Ej.: solo en el patio, con correa, avisar al reservar" />
    </label>
    <label class="campo">
      Descripción (opcional)
      <textarea v-model="f.descripcion" rows="3" maxlength="1000" placeholder="¿Qué tiene de bueno para ir con mascotas? ¿Tienen agua, sombra, un lugar cercado?" />
    </label>
    <label class="campo">
      Dirección
      <input v-model="f.direccion" maxlength="150" />
    </label>
    <div class="fila">
      <label class="campo">
        Localidad
        <input v-model="f.localidad" maxlength="80" required />
      </label>
      <label class="campo">
        Provincia
        <input v-model="f.provincia" maxlength="80" />
      </label>
    </div>
    <div class="campo">
      Ubicación en el mapa
      <small>Tocá el mapa para marcarlo. Sin ubicación no aparece en el mapa ni en "Cerca mío".</small>
      <ClientOnly>
        <MapaPerdidas elegir :punto="punto" alto="260px" @elegir="punto = $event" />
      </ClientOnly>
      <div class="botones">
        <button class="boton secundario" type="button" :disabled="ubicando" @click="miUbicacion"><Icono nombre="map-pin" /> {{ ubicando ? 'Ubicando…' : 'Estoy ahí' }}</button>
        <button v-if="punto" class="enlace" type="button" @click="punto = null">Quitar el punto</button>
      </div>
    </div>
    <div class="fila">
      <label class="campo">
        Web (opcional)
        <input v-model="f.web" maxlength="200" inputmode="url" placeholder="https://…" />
      </label>
      <label class="campo">
        Instagram (opcional)
        <input v-model="f.instagram" maxlength="40" placeholder="@usuario" />
      </label>
    </div>
    <label class="campo">
      Teléfono del lugar (opcional)
      <input v-model="f.telefono" type="tel" maxlength="30" />
    </label>
    <p v-if="errorLocal || error" class="mensaje error">{{ errorLocal || error }}</p>
    <div class="botones">
      <button class="boton" type="submit" :disabled="guardando">{{ guardando ? 'Guardando…' : textoBoton }}</button>
      <button class="boton secundario" type="button" @click="emit('cancelar')">Cancelar</button>
    </div>
  </form>
</template>

<style scoped>
.formulario {
  grid-template-columns: minmax(0, 1fr);
}
.fila {
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
}
.campo input,
.campo select,
.campo textarea {
  min-width: 0;
  width: 100%;
  box-sizing: border-box;
}
.campo small {
  color: var(--texto-suave);
  font-size: 0.85rem;
}
.especies {
  display: flex;
  flex-wrap: wrap;
  gap: 1rem;
  border: none;
  padding: 0;
  margin: 0;
}
.especies legend {
  margin-bottom: 0.3rem;
}
.especies label {
  color: var(--texto);
}
.botones {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
  align-items: center;
}
</style>
