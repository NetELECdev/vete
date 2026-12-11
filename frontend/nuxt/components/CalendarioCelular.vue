<script setup lang="ts">
const api = useApi()
const activo = ref<boolean | null>(null)
const link = ref<{ url: string; webcal: string } | null>(null)
const error = ref('')
const copiado = ref(false)
const confirmar = ref(false)

onMounted(async () => {
  activo.value = (await api.get<{ activo: boolean }>('/mi-calendario').catch(() => ({ activo: false }))).activo
})

async function generar() {
  error.value = ''
  copiado.value = false
  try {
    link.value = await api.post('/mi-calendario')
    activo.value = true
    confirmar.value = false
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo generar'
  }
}

async function apagar() {
  await api.pedir('/mi-calendario', { method: 'DELETE' }).catch(() => {})
  activo.value = false
  link.value = null
}

async function copiar() {
  if (!link.value) return
  await navigator.clipboard.writeText(link.value.url).catch(() => {})
  copiado.value = true
}
</script>

<template>
  <div class="tarjeta formulario">
    <p class="mensaje">
      Sumá a Google Calendar o al calendario del iPhone los turnos, las próximas vacunas y los cuidados de tus mascotas. Se actualiza solo.
    </p>
    <template v-if="link">
      <div class="acciones">
        <a class="boton" :href="link.webcal">Abrir en el calendario</a>
        <button class="boton secundario" type="button" @click="copiar">{{ copiado ? 'Copiado' : 'Copiar link' }}</button>
      </div>
      <details>
        <summary>Cómo agregarlo</summary>
        <p><b>iPhone:</b> tocá "Abrir en el calendario" y confirmá la suscripción.</p>
        <p><b>Google Calendar:</b> en la computadora, entrá a calendar.google.com → Otros calendarios → "+" → Desde URL, y pegá el link.</p>
        <p>El link es personal: quien lo tenga ve tus turnos. Si lo compartiste por error, generá uno nuevo.</p>
      </details>
    </template>
    <p v-else-if="activo" class="mensaje">Ya tenés un calendario activo. Por seguridad no mostramos el link de nuevo: generá uno nuevo si lo necesitás (el anterior deja de andar).</p>
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <div class="acciones">
      <button v-if="!activo" class="boton secundario" type="button" @click="generar">Activar calendario</button>
      <template v-else>
        <button v-if="!confirmar && !link" class="enlace" type="button" @click="confirmar = true">Generar link nuevo</button>
        <button v-if="confirmar" class="enlace" type="button" @click="generar">¿Seguro? El link anterior deja de andar</button>
        <button class="enlace" type="button" @click="apagar">Apagar calendario</button>
      </template>
    </div>
  </div>
</template>

<style scoped>
.acciones {
  display: flex;
  gap: 1rem;
  align-items: center;
  flex-wrap: wrap;
}
details p {
  margin: 0.4rem 0;
  font-size: 0.9rem;
}
summary {
  cursor: pointer;
  color: var(--accion);
  font-weight: 600;
}
</style>
