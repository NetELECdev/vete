export interface Lugar {
  id: string
  nombre: string
  categoria: string
  descripcion: string | null
  condiciones: string | null
  especies: string[]
  direccion: string | null
  localidad: string
  provincia: string | null
  lat: number | null
  lng: number | null
  web: string | null
  instagram: string | null
  telefono: string | null
  es_prueba: boolean
  creado_en: string
  actualizado_en: string
  confirman: number
  niegan: number
  ultima_opinion: string | null
  distancia_km?: number | null
  estado?: string
  motivo?: string | null
  autor?: { nombre: string | null; email: string | null } | null
  opiniones?: { sigue: boolean; comentario: string | null; fecha: string; autor: string }[]
}

export type DatosLugar = Pick<
  Lugar,
  'nombre' | 'categoria' | 'descripcion' | 'condiciones' | 'especies' | 'direccion' | 'localidad' | 'provincia' | 'lat' | 'lng' | 'web' | 'instagram' | 'telefono'
>

export const CATEGORIAS_LUGAR: Record<string, string> = {
  gastronomia: 'Bares y restaurantes',
  alojamiento: 'Alojamientos',
  plaza_parque: 'Plazas y parques',
  playa_rio: 'Playas y ríos',
  comercio: 'Comercios',
  transporte: 'Transporte',
  otro: 'Otros',
}

export const ICONO_LUGAR: Record<string, string> = {
  gastronomia: 'coffee',
  alojamiento: 'bed',
  plaza_parque: 'trees',
  playa_rio: 'beach',
  comercio: 'shopping-bag',
  transporte: 'bus',
  otro: 'map-pin',
}

export const ESPECIES_LUGAR: Record<string, string> = { perro: 'Perros', gato: 'Gatos', otro: 'Otras mascotas' }

export function lugarVacio(): DatosLugar {
  return {
    nombre: '',
    categoria: 'gastronomia',
    descripcion: '',
    condiciones: '',
    especies: ['perro'],
    direccion: '',
    localidad: '',
    provincia: '',
    lat: null,
    lng: null,
    web: '',
    instagram: '',
    telefono: '',
  }
}
