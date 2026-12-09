export class ErrorApi extends Error {
  constructor(public estado: number, mensaje: string) {
    super(mensaje)
  }
}

export function useApi() {
  const base = useRuntimeConfig().public.apiBase as string

  async function pedir<T>(ruta: string, opciones: RequestInit = {}, reintentos = 2): Promise<T> {
    const headers = new Headers(opciones.headers)
    if (opciones.body && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json')
    if (import.meta.client) {
      const token = localStorage.getItem('vete_access_token')
      if (token) headers.set('Authorization', `Bearer ${token}`)
    }
    try {
      const res = await fetch(`${base}${ruta}`, { ...opciones, headers })
      if (!res.ok) {
        const cuerpo = await res.json().catch(() => ({}))
        throw new ErrorApi(res.status, cuerpo.detail ?? `Error ${res.status}`)
      }
      return (await res.json()) as T
    } catch (e) {
      if (!(e instanceof ErrorApi) && reintentos > 0) {
        await new Promise((r) => setTimeout(r, 4000))
        return pedir<T>(ruta, opciones, reintentos - 1)
      }
      throw e
    }
  }

  return { pedir }
}
