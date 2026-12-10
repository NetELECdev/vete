export interface PrestadorPublico {
  id: string
  tipo: string
  nombre: string
  descripcion: string | null
  telefono: string | null
  direccion: string | null
  localidad: string | null
  provincia: string | null
  lat: number | null
  lng: number | null
  logo_url: string | null
  distancia_km?: number | null
}

export interface DatosNegocio {
  tipo: string
  nombre: string
  telefono: string | null
  email: string | null
  direccion: string | null
  localidad: string | null
  provincia: string | null
  descripcion: string | null
  lat: number | null
  lng: number | null
}

export interface ServicioPublico {
  id: string
  nombre: string
  descripcion: string | null
  categoria: string | null
  duracion_min: number
  precio: number | null
}

export const TIPOS_PRESTADOR: Record<string, string> = {
  veterinaria: 'Veterinaria',
  laboratorio: 'Laboratorio',
  especialista: 'Especialista',
  petshop: 'Pet shop',
  paseador: 'Paseador',
  guarderia: 'Guardería',
  peluqueria: 'Peluquería',
  adiestrador: 'Adiestrador',
  refugio: 'Refugio',
  otro: 'Otro',
}

export const esUuid = (v: unknown) =>
  typeof v === 'string' && /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(v)

export function formatoPrecio(n: number | null) {
  if (n === null || n === undefined) return 'Consultar'
  return new Intl.NumberFormat('es-AR', { style: 'currency', currency: 'ARS', maximumFractionDigits: 0 }).format(n)
}

export function formatoDistancia(km: number | null | undefined) {
  if (km === null || km === undefined) return ''
  return km < 1 ? `${Math.round(km * 1000)} m` : `${km.toFixed(1).replace('.', ',')} km`
}

export const ROLES_EQUIPO: Record<string, string> = {
  titular: 'Titular',
  profesional: 'Profesional',
  recepcion: 'Recepción',
}
