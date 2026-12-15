export interface Perfil {
  clave: string
  tipo: 'tutor' | 'negocio' | 'admin'
  nombre: string
  detalle: string
  icono: string
  inicio: string
  negocio?: { id: string; nombre: string; tipo: string; estado: string; rol: string }
}

const CLAVE = 'vete_perfil'

const ICONO_TIPO_NEGOCIO: Record<string, string> = {
  veterinaria: 'stethoscope',
  especialista: 'microscope',
  laboratorio: 'microscope',
  paseador: 'dog',
  guarderia: 'home-heart',
  peluqueria: 'scissors',
  adiestrador: 'school',
  petshop: 'building-store',
  refugio: 'paw',
}

/** Perfiles de la cuenta (tutor, cada negocio y admin) y el que está en uso. */
export function usePerfil() {
  const sesion = useSesion()
  const elegido = useState<string | null>('perfil-elegido', () => null)

  const perfiles = computed<Perfil[]>(() => {
    const yo = sesion.yo.value
    if (!yo) return []
    const lista: Perfil[] = [
      { clave: 'tutor', tipo: 'tutor', nombre: 'Mis mascotas', detalle: 'Tutor', icono: 'paw', inicio: '/' },
    ]
    for (const n of yo.prestadores) {
      lista.push({
        clave: `negocio:${n.id}`,
        tipo: 'negocio',
        nombre: n.nombre,
        detalle: TIPOS_PRESTADOR[n.tipo] ?? 'Negocio',
        icono: ICONO_TIPO_NEGOCIO[n.tipo] ?? 'building-store',
        inicio: `/negocio/${n.id}`,
        negocio: n,
      })
    }
    if (yo.usuario.rol === 'admin') {
      lista.push({ clave: 'admin', tipo: 'admin', nombre: 'Admin de Vete', detalle: 'Administración', icono: 'shield', inicio: '/admin' })
    }
    return lista
  })

  const actual = computed<Perfil | null>(() => {
    const ps = perfiles.value
    if (!ps.length) return null
    return ps.find((p) => p.clave === elegido.value) ?? ps[0]!
  })

  function leerGuardado() {
    if (!import.meta.client || elegido.value) return
    try {
      const g = JSON.parse(localStorage.getItem(CLAVE) ?? 'null') as { usuario: string; perfil: string } | null
      if (g && g.usuario === sesion.yo.value?.usuario.id) elegido.value = g.perfil
    } catch {
      /* sin almacenamiento */
    }
  }

  function guardar(clave: string) {
    elegido.value = clave
    try {
      localStorage.setItem(CLAVE, JSON.stringify({ usuario: sesion.yo.value?.usuario.id, perfil: clave }))
    } catch {
      /* sin almacenamiento */
    }
  }

  /** Cambia de perfil y va a su inicio. */
  function cambiar(clave: string, ir = true) {
    const p = perfiles.value.find((x) => x.clave === clave)
    if (!p) return
    guardar(clave)
    if (ir) navigateTo(p.inicio)
  }

  watch(
    () => sesion.yo.value?.usuario.id,
    () => leerGuardado(),
    { immediate: true },
  )

  return { perfiles, actual, cambiar, guardar }
}

/** Después de ingresar: si no pidió volver a una página puntual, va al inicio del último perfil usado. */
export function destinoTrasIngresar(volver: string, perfil: ReturnType<typeof usePerfil>) {
  if (volver !== '/') return volver
  return perfil.actual.value?.inicio ?? '/'
}
