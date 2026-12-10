export default defineNuxtRouteMiddleware(async (to) => {
  if (import.meta.server) return
  const sesion = useSesion()
  if (!sesion.leer()) return navigateTo({ path: '/ingresar', query: { volver: to.fullPath } })
  if (!sesion.yo.value) {
    try {
      await useApi().cargarYo()
    } catch (e) {
      if (e instanceof ErrorApi && e.estado === 401) {
        sesion.cerrar()
        return navigateTo({ path: '/ingresar', query: { volver: to.fullPath } })
      }
    }
  }
})
