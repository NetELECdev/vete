<script setup lang="ts">
useHead({ title: 'Invitación · Vete', meta: [{ name: 'referrer', content: 'no-referrer' }] })

const route = useRoute()
const api = useApi()
const sesion = useSesion()
const datos = ref<{ negocio: string; tipo: string; rol: string; email: string } | null>(null)
const error = ref('')
const conSesion = ref(false)
const aceptando = ref(false)
const token = computed(() => String(route.params.token || ''))

onMounted(async () => {
  conSesion.value = !!sesion.leer()
  if (!/^[A-Za-z0-9_-]{20,100}$/.test(token.value)) {
    error.value = 'La invitación no existe o ya no es válida'
    return
  }
  try {
    datos.value = await api.get(`/invitaciones/${token.value}`)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo abrir la invitación'
  }
})

async function aceptar() {
  aceptando.value = true
  error.value = ''
  try {
    const r = await api.post<{ prestador_id: string }>(`/invitaciones/${token.value}/aceptar`)
    await api.cargarYo()
    await navigateTo(`/negocio/${r.prestador_id}`, { replace: true })
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo aceptar'
  } finally {
    aceptando.value = false
  }
}
</script>

<template>
  <main class="pagina">
    <h1>Invitación</h1>
    <p v-if="!datos && !error" class="mensaje">Cargando…</p>
    <div v-if="datos" class="tarjeta formulario">
      <p>
        Te invitaron a sumarte a <strong>{{ datos.negocio }}</strong> como
        <strong>{{ ROLES_EQUIPO[datos.rol] ?? datos.rol }}</strong>.
      </p>
      <p class="mensaje">La invitación es para {{ datos.email }}.</p>
      <button v-if="conSesion" class="boton" :disabled="aceptando" @click="aceptar">
        {{ aceptando ? 'Un momento…' : 'Aceptar invitación' }}
      </button>
      <template v-else>
        <NuxtLink class="boton" :to="{ path: '/ingresar', query: { volver: route.fullPath } }">Ingresar para aceptar</NuxtLink>
        <NuxtLink class="boton secundario" :to="{ path: '/ingresar', query: { volver: route.fullPath, modo: 'registro' } }">
          Crear cuenta con ese email
        </NuxtLink>
      </template>
    </div>
    <p v-if="error" class="mensaje error">{{ error }}</p>
  </main>
</template>
