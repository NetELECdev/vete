export interface Sesion {
  access_token: string
  refresh_token: string
  expires_at: number
}

export interface Yo {
  usuario: {
    id: string
    email: string
    nombre: string | null
    telefono: string | null
    rol: 'usuario' | 'admin'
    whatsapp_acepta: boolean
  }
  prestadores: { id: string; nombre: string; tipo: string; estado: string; rol: string }[]
}

const CLAVE = 'vete_sesion'
const MARGEN_SEG = 120
let renovando: Promise<boolean> | null = null

export function useSesion() {
  const conf = useRuntimeConfig().public
  const yo = useState<Yo | null>('vete_yo', () => null)

  function leer(): Sesion | null {
    if (!import.meta.client) return null
    try {
      const s = JSON.parse(localStorage.getItem(CLAVE) || 'null')
      return s?.access_token && s?.refresh_token ? s : null
    } catch {
      return null
    }
  }

  function guardar(s: Sesion) {
    localStorage.setItem(CLAVE, JSON.stringify(s))
  }

  function cerrar() {
    if (import.meta.client) localStorage.removeItem(CLAVE)
    yo.value = null
  }

  async function renovar(): Promise<boolean> {
    if (renovando) return renovando
    renovando = (async () => {
      const s = leer()
      if (!s) return false
      try {
        const res = await fetch(`${conf.supabaseUrl}/auth/v1/token?grant_type=refresh_token`, {
          method: 'POST',
          headers: { apikey: conf.supabaseAnonKey as string, 'Content-Type': 'application/json' },
          body: JSON.stringify({ refresh_token: s.refresh_token }),
        })
        if (res.status === 400 || res.status === 401) {
          cerrar()
          return false
        }
        if (!res.ok) return false
        const d = await res.json()
        guardar({
          access_token: d.access_token,
          refresh_token: d.refresh_token,
          expires_at: d.expires_at ?? Math.floor(Date.now() / 1000) + (d.expires_in ?? 3600),
        })
        return true
      } catch {
        return false
      } finally {
        setTimeout(() => (renovando = null), 0)
      }
    })()
    return renovando
  }

  async function tokenVigente(): Promise<string | null> {
    const s = leer()
    if (!s) return null
    if (s.expires_at - Date.now() / 1000 < MARGEN_SEG) await renovar()
    return leer()?.access_token ?? null
  }

  function urlGoogle() {
    const vuelta = `${window.location.origin}/auth/callback`
    return `${conf.supabaseUrl}/auth/v1/authorize?provider=google&redirect_to=${encodeURIComponent(vuelta)}`
  }

  return { yo, leer, guardar, cerrar, renovar, tokenVigente, urlGoogle }
}
