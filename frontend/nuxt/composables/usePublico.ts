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
  a_domicilio?: boolean
  zona_km?: number | null
  llega?: boolean | null
  resenas?: { promedio: number; cantidad: number } | null
  responde_min?: number | null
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
  modalidad?: 'turno' | 'estadia'
  unidad_precio?: 'servicio' | 'hora' | 'noche' | 'dia'
  capacidad?: number | null
}

export const POR_UNIDAD: Record<string, string> = { servicio: '', hora: ' la hora', noche: ' la noche', dia: ' el día' }

export const TAMANOS: Record<string, string> = { chico: 'Chicos', mediano: 'Medianos', grande: 'Grandes' }

export const ESTADOS_ESTADIA: Record<string, string> = {
  pedida: 'Esperando respuesta',
  confirmada: 'Confirmada',
  rechazada: 'Rechazada',
  cancelada: 'Cancelada',
  finalizada: 'Terminada',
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

export const ESPECIES: Record<string, string> = {
  perro: 'Perro',
  gato: 'Gato',
  ave: 'Ave',
  conejo: 'Conejo',
  roedor: 'Roedor',
  reptil: 'Reptil',
  otro: 'Otro',
}

export const ESTADOS_TURNO: Record<string, string> = {
  pedido: 'Pedido',
  confirmado: 'Confirmado',
  atendido: 'Atendido',
  ausente: 'No vino',
  cancelado: 'Cancelado',
}

export interface Paciente {
  paciente_id: string
  numero_historia: string | null
  notas: string | null
  mascota: {
    id: string
    nombre: string
    especie: string
    raza: string | null
    sexo: string
    fecha_nacimiento: string | null
    nacimiento_aproximado: boolean
    castrada: boolean | null
    microchip: string | null
    color: string | null
    senas: string | null
  }
  tutor: { nombre: string | null; email: string | null; telefono: string | null; whatsapp_acepta: boolean; tiene_cuenta: boolean }
}

export function normalizarCelular(t: string | null | undefined) {
  const solo = (t ?? '').replace(/[^\d+]/g, '')
  if (!solo) return null
  if (solo.startsWith('+')) return solo
  if (solo.startsWith('54')) return `+${solo}`
  return `+549${solo.replace(/^0/, '')}`
}

export function edad(fecha: string | null) {
  if (!fecha) return ''
  const n = new Date(fecha)
  const hoy = new Date()
  let meses = (hoy.getFullYear() - n.getFullYear()) * 12 + hoy.getMonth() - n.getMonth()
  if (hoy.getDate() < n.getDate()) meses--
  if (meses < 12) return `${Math.max(meses, 0)} meses`
  const a = Math.floor(meses / 12)
  return `${a} año${a === 1 ? '' : 's'}`
}

export function fechaLocal(d: Date) {
  const p = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`
}

export interface Mascota {
  id: string
  nombre: string
  especie: string
  raza: string | null
  sexo: string
  fecha_nacimiento: string | null
  nacimiento_aproximado: boolean
  castrada: boolean | null
  microchip: string | null
  color: string | null
  senas: string | null
}

export const TIPOS_PREVENTIVO: Record<string, string> = {
  vacuna: 'Vacuna',
  desparasitacion_interna: 'Desparasitación interna',
  desparasitacion_externa: 'Desparasitación externa',
  otro: 'Otro',
}

export function fechaCorta(iso: string) {
  return new Date(iso.length === 10 ? `${iso}T12:00:00` : iso).toLocaleDateString('es-AR')
}

export function fechaHora(iso: string) {
  return new Date(iso).toLocaleString('es-AR', {
    weekday: 'short',
    day: 'numeric',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export const TIPOS_CUIDADO: Record<string, string> = {
  medicacion: 'Medicación',
  comida: 'Comida',
  higiene: 'Higiene',
  otro: 'Otro',
}

export const ICONO_CUIDADO: Record<string, string> = { medicacion: 'pill', comida: 'tools-kitchen-2', higiene: 'bath', otro: 'pin' }

export interface Toma {
  cuidado_id: string
  mascota_id: string
  mascota: string | null
  tipo: string
  nombre: string
  detalle: string | null
  programado_para: string
  hora: string
  registro: { id: string; omitido: boolean; hecho_en: string } | null
}

export interface PlanCuidado {
  tipo: string
  nombre: string
  detalle?: string | null
  horarios?: string[]
  cada_dias?: number
  desde?: string | null
  hasta?: string | null
  avisar?: boolean
  receta_id?: string | null
}

export const CATEGORIAS_PRODUCTO: Record<string, string> = {
  alimento: 'Alimento',
  snacks: 'Snacks',
  higiene: 'Higiene',
  farmacia: 'Farmacia',
  accesorios: 'Accesorios',
  juguetes: 'Juguetes',
  camas: 'Camas',
  otros: 'Otros',
}

export const ETAPAS_VIDA: Record<string, string> = {
  cachorro: 'Cachorro',
  adulto: 'Adulto',
  senior: 'Senior',
  todas: 'Todas las edades',
}

export interface ProductoPublico {
  id: string
  nombre: string
  marca: string | null
  categoria: string
  especie: string | null
  etapa: string | null
  presentacion_kg: number | null
  proteina_pct: number | null
  grasa_pct: number | null
  descripcion: string | null
  precio: number
  precio_final: number
  en_oferta: boolean
  oferta_hasta: string | null
  disponible: boolean
  ultimas: boolean
  precio_kg: number | null
  proteina_por_mil: number | null
  negocio?: { id: string; nombre: string; localidad: string | null; es_prueba: boolean }
}

export function numeroAR(n: number | null | undefined, decimales = 1) {
  if (n === null || n === undefined) return ''
  return new Intl.NumberFormat('es-AR', { maximumFractionDigits: decimales }).format(n)
}

export function leerNumero(v: unknown): number | null {
  if (v === null || v === undefined) return null
  let t = String(v).trim().replace(/\s|\$/g, '')
  if (!t) return null
  if (t.includes(',')) t = t.replace(/\./g, '').replace(',', '.')
  else if (/^\d{1,3}(\.\d{3})+$/.test(t)) t = t.replace(/\./g, '')
  const n = Number(t)
  return Number.isFinite(n) ? n : NaN
}

export function textoRespuesta(min: number | null | undefined) {
  if (min === null || min === undefined) return ''
  if (min <= 20) return 'Responde en minutos'
  if (min < 60) return `Responde en ~${Math.round(min / 10) * 10} min`
  if (min < 90) return 'Responde en ~1 hora'
  if (min < 24 * 60) return `Responde en ~${Math.round(min / 60)} horas`
  const d = Math.round(min / 1440)
  return `Responde en ~${d} día${d === 1 ? '' : 's'}`
}
