<script setup lang="ts">
const props = defineProps<{
  borrador: {
    nombre: string
    descripcion: string | null
    duracion_min: number
    precio: number | null
    activo: boolean
    modalidad: 'turno' | 'estadia'
    unidad_precio: 'servicio' | 'hora' | 'noche' | 'dia'
    capacidad: number | null
  }
  guardando: boolean
  error: string
  puedeBorrar?: boolean
}>()
defineEmits<{ guardar: []; cancelar: []; borrar: [] }>()
const confirmarBorrado = ref(false)

watch(
  () => props.borrador.modalidad,
  (m) => {
    const porTiempo = ['noche', 'dia'].includes(props.borrador.unidad_precio)
    if (m === 'estadia' && !porTiempo) props.borrador.unidad_precio = 'noche'
    if (m === 'turno' && porTiempo) props.borrador.unidad_precio = 'servicio'
    if (m === 'estadia' && !props.borrador.capacidad) props.borrador.capacidad = 1
  },
)
</script>

<template>
  <form class="tarjeta formulario" @submit.prevent="$emit('guardar')">
    <label class="campo">
      Servicio
      <input v-model="borrador.nombre" required minlength="2" maxlength="120" placeholder="Ej.: Consulta general" />
    </label>
    <div class="fila">
      <label class="campo">
        Cómo se reserva
        <select v-model="borrador.modalidad">
          <option value="turno">Por turno (día y hora)</option>
          <option value="estadia">Estadía (por noche o día, con cupo)</option>
        </select>
      </label>
      <label class="campo">
        El precio es
        <select v-model="borrador.unidad_precio">
          <template v-if="borrador.modalidad === 'turno'">
            <option value="servicio">Por servicio</option>
            <option value="hora">Por hora</option>
          </template>
          <template v-else>
            <option value="noche">Por noche</option>
            <option value="dia">Por día</option>
          </template>
        </select>
      </label>
      <label v-if="borrador.modalidad === 'estadia'" class="campo">
        Lugares a la vez
        <input v-model.number="borrador.capacidad" type="number" min="1" max="200" required />
      </label>
    </div>
    <div class="fila">
      <label class="campo">
        Precio ($)
        <input v-model.number="borrador.precio" type="number" min="0" step="1" placeholder="Vacío = a consultar" />
      </label>
      <label v-if="borrador.modalidad === 'turno'" class="campo">
        Duración (min)
        <input v-model.number="borrador.duracion_min" type="number" min="5" max="600" step="5" required />
      </label>
    </div>
    <label class="campo">
      Descripción (opcional)
      <input v-model="borrador.descripcion" maxlength="500" />
    </label>
    <label class="activo">
      <input v-model="borrador.activo" type="checkbox" />
      Visible en la ficha pública
    </label>
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <div class="acciones">
      <button class="boton" :disabled="guardando">{{ guardando ? 'Guardando…' : 'Guardar' }}</button>
      <button class="boton secundario" type="button" @click="$emit('cancelar')">Cancelar</button>
    </div>
    <template v-if="puedeBorrar">
      <button v-if="!confirmarBorrado" class="enlace borrar" type="button" @click="confirmarBorrado = true">
        Borrar servicio
      </button>
      <span v-else class="borrar">
        ¿Seguro? <button class="enlace" type="button" :disabled="guardando" @click="$emit('borrar')">Sí, borrar</button>
      </span>
    </template>
  </form>
</template>

<style scoped>
.activo {
  display: flex;
  gap: 0.5rem;
  align-items: center;
  font-size: 0.9rem;
}
.acciones {
  display: flex;
  gap: 0.5rem;
}
.borrar {
  justify-self: start;
  color: var(--peligro);
  font-size: 0.9rem;
}
.borrar .enlace,
.enlace.borrar {
  color: var(--peligro);
}
</style>
