export default defineNuxtRouteMiddleware(() => {
  if (import.meta.server) return
  if (useSesion().yo.value?.usuario.rol !== 'admin') return navigateTo('/explorar')
})
