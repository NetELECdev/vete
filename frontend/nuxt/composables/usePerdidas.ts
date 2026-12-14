export interface AvisoPerdida {
  id: string
  tipo: 'perdida' | 'encontrada'
  especie: string
  nombre: string | null
  sexo: string
  tamano: string | null
  color: string | null
  descripcion: string
  fotos: string[]
  zona: string
  lat: number | null
  lng: number | null
  ocurrido_el: string
  telefono?: string | null
  estado: 'activa' | 'resuelta' | 'oculta'
  resuelta_en: string | null
  es_prueba: boolean
  creado_en: string
  distancia_km?: number | null
  mascota_id?: string | null
  usuario_id?: string
  oculta_motivo?: string | null
  reportes?: number
}

export interface ContactoAviso {
  id: string
  mensaje: string
  telefono: string | null
  creado_en: string
  autor: { nombre: string | null; email: string | null } | null
}

export interface MiAviso extends AvisoPerdida {
  contactos: ContactoAviso[]
}

export interface Placa {
  codigo: string
  activa: boolean
  mensaje: string | null
  mostrar_telefono: boolean
  telefono: string | null
  mostrar_salud: boolean
}

export interface Hallazgo {
  id: string
  nombre: string | null
  telefono: string | null
  mensaje: string
  lat: number | null
  lng: number | null
  creado_en: string
}

export interface PlacaPublica {
  mascota: { nombre: string; especie: string; raza: string | null; sexo: string; color: string | null; foto: string | null }
  mensaje: string | null
  telefono: string | null
  salud: string[]
  perdida_id: string | null
}

export const TIPOS_AVISO: Record<string, string> = { perdida: 'Se perdió', encontrada: 'Encontrada' }
export const TAMANOS_AVISO: Record<string, string> = { chico: 'Chico', mediano: 'Mediano', grande: 'Grande' }

export function tituloAviso(a: AvisoPerdida) {
  const especie = (ESPECIES[a.especie] ?? a.especie).toLowerCase()
  if (a.tipo === 'perdida') return a.nombre ? `Se perdió ${a.nombre}` : `Se perdió un ${especie}`
  return a.nombre ? `Encontraron a ${a.nombre}` : `Encontraron un ${especie}`
}

export function fechaAviso(iso: string) {
  const [a, m, d] = iso.slice(0, 10).split('-').map(Number)
  return new Date(a!, m! - 1, d!).toLocaleDateString('es-AR', { day: 'numeric', month: 'long' })
}

export function linkWhatsapp(tel: string, texto: string) {
  let n = tel.replace(/\D/g, '')
  if (!tel.trim().startsWith('+') && !n.startsWith('54')) n = `54${n.replace(/^0/, '')}`
  return `https://wa.me/${n}?text=${encodeURIComponent(texto)}`
}
