export default defineNuxtPlugin(() => {
  const sesion = useSesion()
  sesion.tokenVigente()
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'visible') sesion.tokenVigente()
  })
  setInterval(() => sesion.tokenVigente(), 5 * 60 * 1000)
})
