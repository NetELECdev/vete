<script setup lang="ts">
const api = useApi()
const sesion = useSesion()
const u = sesion.yo.value!.usuario
const datos = reactive({
  nombre: u.nombre ?? '',
  telefono: u.telefono ?? '',
  whatsapp_acepta: u.whatsapp_acepta ?? false,
})
// Lo último guardado: el botón aparece solo si cambió algo
const original = ref({ ...datos })
const cambio = computed(
  () =>
    datos.nombre.trim() !== original.value.nombre.trim() ||
    datos.telefono.trim() !== original.value.telefono.trim() ||
    datos.whatsapp_acepta !== original.value.whatsapp_acepta,
)
watch(cambio, (v) => v && (aviso.value = ''))
const guardando = ref(false)
const aviso = ref('')
const error = ref('')

async function guardar() {
  aviso.value = ''
  error.value = ''
  guardando.value = true
  try {
    const telefono = normalizarCelular(datos.telefono)
    sesion.yo.value = await api.put<Yo>('/auth/yo', {
      nombre: datos.nombre,
      telefono,
      whatsapp_acepta: datos.whatsapp_acepta,
    })
    datos.telefono = telefono ?? ''
    original.value = { ...datos }
    aviso.value = 'Datos guardados'
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudieron guardar'
  } finally {
    guardando.value = false
  }
}
</script>

<template>
  <form class="tarjeta formulario" @submit.prevent="guardar">
    <label class="campo">
      Nombre y apellido
      <input v-model="datos.nombre" required minlength="2" maxlength="80" autocomplete="name" />
    </label>
    <label class="campo">
      Celular
      <input v-model="datos.telefono" type="tel" autocomplete="tel" placeholder="Ej.: 2625 123456" />
      <small>Con código de área y sin el 15. Le agregamos solo el +54 9.</small>
    </label>
    <label class="acepto">
      <input v-model="datos.whatsapp_acepta" type="checkbox" />
      Acepto recibir avisos de turnos, vacunas y reservas por WhatsApp
    </label>
    <small class="nota">Los avisos también te llegan por email a {{ u.email }}.</small>
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-if="aviso" class="mensaje ok">{{ aviso }}</p>
    <button v-if="cambio || guardando" class="boton" :disabled="guardando">{{ guardando ? 'Guardando…' : 'Guardar mis datos' }}</button>
  </form>
</template>

<style scoped>
.campo small,
.nota {
  color: var(--texto-suave);
  font-size: 0.8rem;
}
.acepto {
  display: flex;
  gap: 0.5rem;
  align-items: flex-start;
  font-size: 0.9rem;
}
</style>
