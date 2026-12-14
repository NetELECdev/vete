import type { Yo } from './useSesion'

export class ErrorApi extends Error {
  constructor(public estado: number, mensaje: string) {
    super(mensaje)
  }
}

function mensajeDe(cuerpo: any, estado: number): string {
  if (typeof cuerpo?.detail === 'string') return cuerpo.detail
  if (Array.isArray(cuerpo?.detail)) {
    const msg = cuerpo.detail.find((d: any) => typeof d?.msg === 'string' && d.msg.startsWith('Value error, '))?.msg
    return msg ? msg.replace('Value error, ', '') : 'Revisá los datos ingresados'
  }
  return `Error ${estado}`
}

export function useApi() {
  const base = useRuntimeConfig().public.apiBase as string
  const sesion = useSesion()

  async function pedir<T>(ruta: string, opciones: RequestInit = {}, reintentos = 2, renovado = false): Promise<T> {
    const headers = new Headers(opciones.headers)
    if (opciones.body && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json')
    const token = import.meta.client ? await sesion.tokenVigente() : null
    if (token) headers.set('Authorization', `Bearer ${token}`)
    let res: Response
    try {
      res = await fetch(`${base}${ruta}`, { ...opciones, headers })
    } catch (e) {
      if (reintentos > 0) {
        await new Promise((r) => setTimeout(r, 4000))
        return pedir<T>(ruta, opciones, reintentos - 1, renovado)
      }
      throw new ErrorApi(0, 'No hay conexión con el servidor')
    }
    if (res.status === 401 && token && !renovado && (await sesion.renovar())) {
      return pedir<T>(ruta, opciones, reintentos, true)
    }
    if (!res.ok) {
      const cuerpo = await res.json().catch(() => ({}))
      throw new ErrorApi(res.status, mensajeDe(cuerpo, res.status))
    }
    return (await res.json()) as T
  }

  const get = <T>(ruta: string) => pedir<T>(ruta)
  const post = <T>(ruta: string, datos?: unknown) =>
    pedir<T>(ruta, { method: 'POST', body: datos === undefined ? undefined : JSON.stringify(datos) })
  const put = <T>(ruta: string, datos: unknown) => pedir<T>(ruta, { method: 'PUT', body: JSON.stringify(datos) })

  async function cargarYo() {
    sesion.yo.value = await get<Yo>('/auth/yo')
    return sesion.yo.value
  }

  return { pedir, get, post, put, cargarYo }
}
