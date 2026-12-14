export interface Campana {
  id: string
  prestador_id: string
  titulo: string
  tipo: 'dinero' | 'insumos' | 'voluntariado' | 'castracion' | 'vacunacion' | 'otro'
  descripcion: string | null
  necesita: string | null
  meta_monto: number | null
  recaudado_extra?: number
  recaudado: number
  aportes: number
  alias_pago: string | null
  titular_cuenta: string | null
  link_pago: string | null
  lugar: string | null
  desde: string
  hasta: string | null
  foto: string | null
  estado: 'activa' | 'pausada' | 'terminada'
  vigente?: boolean
  por_confirmar?: number
  organiza?: {
    id: string
    nombre: string
    tipo?: string
    direccion?: string | null
    localidad?: string | null
    telefono?: string | null
    es_prueba?: boolean
  } | null
}

export interface AporteCampana {
  id: string
  tipo: 'dinero' | 'insumos' | 'voluntariado'
  monto: number | null
  detalle: string | null
  estado: 'avisado' | 'recibido' | 'no_recibido'
  creado_en: string
  persona?: { nombre: string | null; email: string | null; telefono: string | null } | null
}

export const TIPOS_CAMPANA: Record<string, string> = {
  dinero: 'Donaciones',
  insumos: 'Insumos',
  voluntariado: 'Voluntariado',
  castracion: 'Castración',
  vacunacion: 'Vacunación',
  otro: 'Otra',
}

export const ICONO_CAMPANA: Record<string, string> = {
  dinero: 'heart',
  insumos: 'package',
  voluntariado: 'hand-stop',
  castracion: 'scissors',
  vacunacion: 'vaccine',
  otro: 'speakerphone',
}

export const ESTADOS_APORTE: Record<string, string> = {
  avisado: 'Avisado',
  recibido: 'Recibido',
  no_recibido: 'No llegó',
}

export const ESTADOS_CAMPANA: Record<string, string> = { activa: 'Activa', pausada: 'Pausada', terminada: 'Terminada' }

export function avanceCampana(c: Campana) {
  if (!c.meta_monto) return null
  return Math.min(100, Math.round((c.recaudado / c.meta_monto) * 100))
}
