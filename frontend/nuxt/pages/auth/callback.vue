<script setup lang="ts">
const perfil = usePerfil()
const sesion = useSesion()
const api = useApi()
const error = ref('')

onMounted(async () => {
  const p = new URLSearchParams(window.location.hash.replace(/^#/, ''))
  const q = new URLSearchParams(window.location.search)
  const falla = p.get('error_description') || q.get('error_description')
  if (falla) {
    error.value = falla.replace(/\+/g, ' ')
    return
  }
  const access = p.get('access_token')
  const refresh = p.get('refresh_token')
  if (!access || !refresh) {
    error.value = 'El link no trajo una sesión válida. Probá ingresar de nuevo.'
    return
  }
  const vence = Number(p.get('expires_at')) || Math.floor(Date.now() / 1000) + Number(p.get('expires_in') || 3600)
  sesion.guardar({ access_token: access, refresh_token: refresh, expires_at: vence })
  history.replaceState(null, '', window.location.pathname)
  try {
    await api.cargarYo()
    const volver = localStorage.getItem('vete_volver') || '/'
    localStorage.removeItem('vete_volver')
    await navigateTo(destinoTrasIngresar(/^\/(?!\/)/.test(volver) ? volver : '/', perfil, sesion.yo.value), { replace: true })
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo completar el ingreso'
  }
})
</script>

<template>
  <main class="pagina">
    <p v-if="!error">Ingresando…</p>
    <div v-else class="tarjeta formulario">
      <p class="mensaje error">{{ error }}</p>
      <NuxtLink class="boton" to="/ingresar">Volver a ingresar</NuxtLink>
    </div>
  </main>
</template>
