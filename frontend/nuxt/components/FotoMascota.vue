<script setup lang="ts">
const props = defineProps<{ foto: string | null | undefined; especie: string; mascotaId: string; prestadorId?: string | null; editable?: boolean }>()
const emit = defineEmits<{ cambiada: [] }>()
const { cambiarFoto } = useArchivos()
const subiendo = ref(false)
const error = ref('')
const icono: Record<string, string> = { perro: 'dog', gato: 'cat', ave: 'feather', conejo: 'carrot', roedor: 'cheese', reptil: 'dragon', otro: 'paw' }

async function elegir(e: Event) {
  const input = e.target as HTMLInputElement
  const archivo = input.files?.[0]
  input.value = ''
  if (!archivo) return
  subiendo.value = true
  error.value = ''
  try {
    await cambiarFoto(archivo, props.mascotaId, props.prestadorId)
    emit('cambiada')
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'No se pudo subir la foto'
  } finally {
    subiendo.value = false
  }
}
</script>

<template>
  <div class="foto-mascota">
    <label :class="['marco', { editable }]">
      <img v-if="foto" :src="foto" alt="" />
      <span v-else aria-hidden="true"><Icono :nombre="icono[especie] ?? 'paw'" /></span>
      <input v-if="editable" type="file" accept="image/jpeg,image/png,image/webp" :disabled="subiendo" @change="elegir" />
      <small v-if="editable" class="cambiar">{{ subiendo ? 'Subiendo…' : foto ? 'Cambiar' : 'Agregar foto' }}</small>
    </label>
    <small v-if="error" class="mensaje error">{{ error }}</small>
  </div>
</template>

<style scoped>
.foto-mascota {
  display: grid;
  gap: 0.25rem;
  justify-items: start;
}
.marco {
  position: relative;
  width: 88px;
  height: 88px;
  border-radius: 50%;
  overflow: hidden;
  background: var(--acento-suave);
  display: grid;
  place-items: center;
  font-size: 2.5rem;
}
.marco.editable {
  cursor: pointer;
}
.marco img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.marco input {
  position: absolute;
  inset: 0;
  opacity: 0;
  cursor: pointer;
}
.cambiar {
  position: absolute;
  bottom: 0;
  inset-inline: 0;
  text-align: center;
  font-size: 0.7rem;
  padding: 0.15rem 0;
  background: rgb(0 0 0 / 0.55);
  color: #fff;
  pointer-events: none;
}
</style>
