export interface LeccionPrograma {
  id?: string
  orden?: number
  titulo: string
  cuerpo: string | null
  minutos: number | null
}

export interface Contenido {
  id: string
  prestador_id: string | null
  tipo: 'noticia' | 'consejo' | 'programa'
  tema: string
  especies: string[]
  titulo: string
  resumen: string | null
  cuerpo?: string | null
  foto: string | null
  estado?: 'borrador' | 'publicado' | 'oculto'
  oculto_motivo?: string | null
  es_prueba?: boolean
  publicado_en: string | null
  creado_en: string
  lecciones_total?: number
  lecciones?: LeccionPrograma[]
  autor?: { id: string; nombre: string; tipo: string } | null
}

export const TIPOS_CONTENIDO: Record<string, string> = { consejo: 'Consejo', noticia: 'Noticia', programa: 'Programa' }

export const TEMAS: Record<string, string> = {
  salud: 'Salud',
  alimentacion: 'Alimentación',
  comportamiento: 'Comportamiento',
  adiestramiento: 'Adiestramiento',
  cuidados: 'Cuidados',
  adopcion: 'Adopción',
  otro: 'Otro',
}

export const ICONO_CONTENIDO: Record<string, string> = { consejo: 'bulb', noticia: 'news', programa: 'target' }

export function autorContenido(c: Contenido) {
  return c.autor?.nombre ?? 'Vete'
}
