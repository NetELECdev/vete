export type ModoTema = 'auto' | 'claro' | 'oscuro'

const CLAVE = 'vete_tema'

export function useTema() {
  const modo = useState<ModoTema>('tema-modo', () => 'auto')
  const oscuro = useState<boolean>('tema-oscuro', () => false)

  function sistemaOscuro() {
    return typeof matchMedia === 'function' && matchMedia('(prefers-color-scheme: dark)').matches
  }

  function aplicar() {
    if (!import.meta.client) return
    oscuro.value = modo.value === 'oscuro' || (modo.value === 'auto' && sistemaOscuro())
    document.documentElement.dataset.tema = oscuro.value ? 'oscuro' : 'claro'
  }

  function elegir(m: ModoTema) {
    modo.value = m
    try {
      if (m === 'auto') localStorage.removeItem(CLAVE)
      else localStorage.setItem(CLAVE, m)
    } catch {
      /* sin almacenamiento */
    }
    aplicar()
  }

  function iniciar() {
    if (!import.meta.client) return
    let guardado: string | null = null
    try {
      guardado = localStorage.getItem(CLAVE)
    } catch {
      /* sin almacenamiento */
    }
    modo.value = guardado === 'claro' || guardado === 'oscuro' ? guardado : 'auto'
    aplicar()
    matchMedia('(prefers-color-scheme: dark)').addEventListener?.('change', () => {
      if (modo.value === 'auto') aplicar()
    })
  }

  return { modo, oscuro, elegir, iniciar }
}

export const OPCIONES_TEMA: { valor: ModoTema; icono: string; texto: string }[] = [
  { valor: 'auto', icono: 'sun-moon', texto: 'Automático (como el celular)' },
  { valor: 'claro', icono: 'sun', texto: 'Claro' },
  { valor: 'oscuro', icono: 'moon', texto: 'Oscuro' },
]
