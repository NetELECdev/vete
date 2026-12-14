export interface PreventivoCarnet {
  tipo: string
  producto: string
  lote: string | null
  aplicada_en: string
  proxima_en: string | null
  cargada_por_tutor: boolean
  negocio: { nombre: string; localidad: string | null } | null
}

export interface Carnet {
  mascota: {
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
    foto: string | null
    fallecida_en: string | null
  }
  peso: { kg: number; fecha: string } | null
  condiciones: { tipo: string; descripcion: string }[]
  preventivos: PreventivoCarnet[]
  contacto: { nombre: string | null; telefono: string | null } | null
  generado_en: string
  vence_en?: string
}

export interface CarnetLink {
  id: string
  etiqueta: string | null
  incluir_contacto: boolean
  vence_en: string
  revocado_en: string | null
  vistas: number
  ultima_vista_en: string | null
  creado_en: string
  creador: { nombre: string | null } | null
  activo: boolean
}
