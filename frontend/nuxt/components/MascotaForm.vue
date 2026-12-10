<script setup lang="ts">
const props = defineProps<{ inicial?: Mascota | null; guardando: boolean; error: string }>()
const emit = defineEmits<{ guardar: [cuerpo: Record<string, unknown>]; cancelar: [] }>()

const m = props.inicial
const d = reactive({
  nombre: m?.nombre ?? '',
  especie: m?.especie ?? 'perro',
  raza: m?.raza ?? '',
  sexo: m?.sexo ?? 'desconocido',
  fecha_nacimiento: m?.fecha_nacimiento ?? '',
  nacimiento_aproximado: m?.nacimiento_aproximado ?? false,
  castrada: m?.castrada === null || m?.castrada === undefined ? '' : String(m.castrada),
  microchip: m?.microchip ?? '',
  color: m?.color ?? '',
  senas: m?.senas ?? '',
})
const hoy = fechaLocal(new Date())

function enviar() {
  const vacio = (v: string) => (v.trim() === '' ? null : v.trim())
  emit('guardar', {
    nombre: d.nombre.trim(),
    especie: d.especie,
    raza: vacio(d.raza),
    sexo: d.sexo,
    fecha_nacimiento: vacio(d.fecha_nacimiento),
    nacimiento_aproximado: d.nacimiento_aproximado,
    castrada: d.castrada === '' ? null : d.castrada === 'true',
    microchip: vacio(d.microchip.replace(/\D/g, '')),
    color: vacio(d.color),
    senas: vacio(d.senas),
  })
}
</script>

<template>
  <form class="tarjeta formulario" @submit.prevent="enviar">
    <div class="fila">
      <label class="campo">
        Nombre
        <input v-model="d.nombre" required maxlength="60" />
      </label>
      <label class="campo">
        Especie
        <select v-model="d.especie">
          <option v-for="(e, clave) in ESPECIES" :key="clave" :value="clave">{{ e }}</option>
        </select>
      </label>
    </div>
    <div class="fila">
      <label class="campo">
        Raza
        <input v-model="d.raza" maxlength="60" placeholder="Mestizo, caniche…" />
      </label>
      <label class="campo">
        Sexo
        <select v-model="d.sexo">
          <option value="macho">Macho</option>
          <option value="hembra">Hembra</option>
          <option value="desconocido">No sé</option>
        </select>
      </label>
    </div>
    <div class="fila">
      <label class="campo">
        Nacimiento
        <input v-model="d.fecha_nacimiento" type="date" :max="hoy" />
      </label>
      <label class="campo">
        Castrado/a
        <select v-model="d.castrada">
          <option value="">No sé</option>
          <option value="true">Sí</option>
          <option value="false">No</option>
        </select>
      </label>
    </div>
    <label class="chico">
      <input v-model="d.nacimiento_aproximado" type="checkbox" />
      La fecha es aproximada
    </label>
    <div class="fila">
      <label class="campo">
        Microchip (opcional)
        <input v-model="d.microchip" inputmode="numeric" maxlength="15" />
      </label>
      <label class="campo">
        Color
        <input v-model="d.color" maxlength="60" />
      </label>
    </div>
    <label class="campo">
      Señas particulares
      <input v-model="d.senas" maxlength="300" />
    </label>
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <div class="acciones">
      <button class="boton" :disabled="guardando">{{ guardando ? 'Guardando…' : 'Guardar' }}</button>
      <button class="enlace" type="button" @click="emit('cancelar')">Cancelar</button>
    </div>
  </form>
</template>

<style scoped>
.chico {
  font-size: 0.9rem;
  display: flex;
  gap: 0.4rem;
  align-items: center;
}
.acciones {
  display: flex;
  gap: 1rem;
  align-items: center;
}
</style>
