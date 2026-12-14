export interface Adopcion {
  id: string
  prestador_id: string
  nombre: string
  especie: string
  sexo: 'macho' | 'hembra' | 'desconocido'
  tamano: 'chico' | 'mediano' | 'grande' | null
  fecha_nacimiento: string | null
  castrada: boolean
  vacunada: boolean
  desparasitada: boolean
  descripcion: string | null
  requisitos: string | null
  fotos: string[]
  fotos_ruta?: string[]
  estado: 'disponible' | 'reservada' | 'adoptada' | 'pausada'
  adoptada_en: string | null
  creado_en: string
  solicitudes?: number
  refugio?: {
    id: string
    nombre: string
    tipo?: string
    direccion?: string | null
    localidad?: string | null
    provincia?: string | null
    telefono?: string | null
    es_prueba?: boolean
  } | null
}

export interface SolicitudAdopcion {
  id: string
  mensaje: string
  vivienda: string
  patio: boolean
  chicos: boolean
  otras_mascotas: string | null
  telefono: string | null
  estado: 'enviada' | 'en_charla' | 'aprobada' | 'rechazada' | 'cancelada'
  respuesta: string | null
  creado_en: string
  comparte_antecedentes?: boolean
  antecedentes?: Antecedentes | null
  persona?: { nombre: string | null; email: string | null; telefono: string | null } | null
}

export const ESTADOS_ADOPCION: Record<string, string> = {
  disponible: 'En adopción',
  reservada: 'Reservada',
  adoptada: 'Adoptada',
  pausada: 'Pausada',
}

export const ESTADOS_SOLICITUD: Record<string, string> = {
  enviada: 'Enviada',
  en_charla: 'En charla',
  aprobada: 'Adopción hecha',
  rechazada: 'No avanzó',
  cancelada: 'Cancelada',
}

export const VIVIENDAS: Record<string, string> = {
  casa: 'Casa',
  departamento: 'Departamento',
  campo: 'Campo o chacra',
  otro: 'Otro',
}

export const SEXOS: Record<string, string> = { macho: 'Macho', hembra: 'Hembra', desconocido: 'Sin dato' }
export const TAMANO_UNO: Record<string, string> = { chico: 'Chico', mediano: 'Mediano', grande: 'Grande' }

export const ICONO_ESPECIE: Record<string, string> = {
  perro: 'dog',
  gato: 'cat',
  ave: 'feather',
  conejo: 'carrot',
  roedor: 'cheese',
  reptil: 'dragon',
  otro: 'paw',
}

export function resumenAdopcion(a: Adopcion) {
  return [
    ESPECIES[a.especie] ?? a.especie,
    a.sexo !== 'desconocido' ? SEXOS[a.sexo] : '',
    a.tamano ? TAMANO_UNO[a.tamano] : '',
    a.fecha_nacimiento ? edad(a.fecha_nacimiento) : '',
  ]
    .filter(Boolean)
    .join(' · ')
}

export function estadoSolicitudEtiqueta(e: string) {
  if (e === 'rechazada' || e === 'cancelada') return 'rechazado'
  if (e === 'enviada') return 'pendiente'
  return 'aprobado'
}

export interface Antecedentes {
  miembro_desde: string | null
  mascotas: number
  mascotas_al_dia: number
  mascotas_con_vencidos: number
  mascotas_sin_registros: number
  turnos_atendidos: number
  turnos_ausentes: number
  estadias_finalizadas: number
  estadias_canceladas: number
  adopciones_previas: number
  calificaciones: number
  promedio: number | null
  comentarios: { puntaje: number; comentario: string; negocio: string; tipo: string; fecha: string }[]
}
