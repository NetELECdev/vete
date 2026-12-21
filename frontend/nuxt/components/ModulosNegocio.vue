<script setup lang="ts">
const props = defineProps<{ prestadorId: string; opcionales: string[]; elegidos: string[] }>()
const emit = defineEmits<{ guardado: [unknown] }>()

const api = useApi()
const seleccion = ref<string[]>([...props.elegidos])
const guardando = ref(false)
const aviso = ref('')
const cambio = computed(() => [...seleccion.value].sort().join() !== [...props.elegidos].sort().join())

watch(
  () => props.elegidos,
  (v) => (seleccion.value = [...v]),
)

async function guardar() {
  guardando.value = true
  aviso.value = ''
  try {
    emit('guardado', await api.put(`/prestadores/${props.prestadorId}/modulos`, { modulos: seleccion.value }))
    aviso.value = 'Listo. Las pestañas ya se actualizaron.'
  } catch (e) {
    aviso.value = e instanceof Error ? e.message : 'No se pudo guardar'
  } finally {
    guardando.value = false
  }
}
</script>

<template>
  <div class="tarjeta formulario">
    <p class="mensaje">Prendé lo que también ofrece tu negocio. Lo básico de tu tipo de negocio ya está siempre.</p>
    <label v-for="m in opcionales" :key="m" class="opcion">
      <input v-model="seleccion" type="checkbox" :value="m" />
      <span class="icono"><Icono :nombre="INFO_MODULO[m as Modulo]?.icono ?? 'tag'" tam="20" /></span>
      <span>
        <strong>{{ INFO_MODULO[m as Modulo]?.titulo ?? m }}</strong>
        <small>{{ INFO_MODULO[m as Modulo]?.texto }}</small>
      </span>
    </label>
    <button v-if="cambio || guardando" class="boton" type="button" :disabled="guardando" @click="guardar">
      {{ guardando ? 'Guardando…' : 'Guardar módulos' }}
    </button>
    <p v-if="aviso" class="mensaje">{{ aviso }}</p>
  </div>
</template>

<style scoped>
.opcion {
  display: flex;
  align-items: center;
  gap: 0.7rem;
  cursor: pointer;
}
.opcion input {
  width: 1.2rem;
  height: 1.2rem;
  flex-shrink: 0;
}
.opcion .icono {
  display: grid;
  place-items: center;
  width: 36px;
  height: 36px;
  flex-shrink: 0;
  border-radius: var(--radio-icono);
  background: var(--acento-suave);
}
.opcion small {
  display: block;
  color: var(--texto-suave);
}
</style>
