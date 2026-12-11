export interface ItemCarrito {
  producto_id: string
  nombre: string
  precio: number
  cantidad: number
}

export interface Carrito {
  prestador_id: string
  prestador_nombre: string
  items: ItemCarrito[]
}

const CLAVE = 'vete_carrito'

export function useCarrito() {
  const carrito = useState<Carrito | null>('vete_carrito', () => null)
  const cargado = useState('vete_carrito_cargado', () => false)

  function cargar() {
    if (!import.meta.client || cargado.value) return
    cargado.value = true
    try {
      const crudo = localStorage.getItem(CLAVE)
      carrito.value = crudo ? (JSON.parse(crudo) as Carrito) : null
    } catch {
      carrito.value = null
    }
  }

  function guardar() {
    if (!import.meta.client) return
    if (carrito.value && carrito.value.items.length) localStorage.setItem(CLAVE, JSON.stringify(carrito.value))
    else {
      carrito.value = null
      localStorage.removeItem(CLAVE)
    }
  }

  function cantidad(productoId: string) {
    return carrito.value?.items.find((i) => i.producto_id === productoId)?.cantidad ?? 0
  }

  function esDeOtroNegocio(prestadorId: string) {
    return !!carrito.value && carrito.value.items.length > 0 && carrito.value.prestador_id !== prestadorId
  }

  function cambiar(prestadorId: string, prestadorNombre: string, p: { id: string; nombre: string; precio_final: number }, delta: number) {
    cargar()
    if (!carrito.value || carrito.value.prestador_id !== prestadorId) {
      carrito.value = { prestador_id: prestadorId, prestador_nombre: prestadorNombre, items: [] }
    }
    const item = carrito.value.items.find((i) => i.producto_id === p.id)
    if (item) {
      item.cantidad = Math.min(99, item.cantidad + delta)
      item.precio = p.precio_final
      if (item.cantidad <= 0) carrito.value.items = carrito.value.items.filter((i) => i.producto_id !== p.id)
    } else if (delta > 0) {
      carrito.value.items.push({ producto_id: p.id, nombre: p.nombre, precio: p.precio_final, cantidad: Math.min(99, delta) })
    }
    guardar()
  }

  function vaciar() {
    carrito.value = null
    guardar()
  }

  const subtotal = computed(() => (carrito.value?.items ?? []).reduce((s, i) => s + i.precio * i.cantidad, 0))
  const unidades = computed(() => (carrito.value?.items ?? []).reduce((s, i) => s + i.cantidad, 0))

  return { carrito, cargar, cantidad, cambiar, vaciar, esDeOtroNegocio, subtotal, unidades }
}

export const ESTADOS_PEDIDO: Record<string, string> = {
  nuevo: 'Nuevo',
  confirmado: 'Confirmado',
  listo: 'Listo para retirar',
  enviado: 'En camino',
  entregado: 'Entregado',
  cancelado: 'Cancelado',
}

export interface Pedido {
  id: string
  numero: number
  prestador_id: string
  usuario_id: string | null
  estado: string
  entrega: 'retiro' | 'envio'
  direccion: string | null
  telefono: string | null
  nota: string | null
  subtotal: number
  envio_costo: number
  total: number
  cancelado_por: string | null
  motivo_cancelacion: string | null
  cupon_codigo: string | null
  descuento_cupon: number
  puntos_usados: number
  descuento_puntos: number
  puntos_ganados: number
  creado_en: string
  items: { id: string; producto_id: string | null; nombre: string; marca: string | null; precio_unitario: number; cantidad: number; subtotal: number }[]
  negocio?: { id: string; nombre: string; telefono: string | null; direccion: string | null; es_prueba: boolean } | null
  cliente?: { nombre: string | null; email: string | null; telefono: string | null } | null
}

export interface Cotizacion {
  subtotal: number
  envio: number
  cupon: { codigo: string; descripcion: string | null } | null
  descuento_cupon: number
  puntos_usados: number
  descuento_puntos: number
  total: number
  puntos_activo: boolean
  saldo_puntos: number
  puntos_maximos: number
  valor_punto: number
  puntos_minimo_canje: number
}

export const MEDIOS_PAGO: Record<string, string> = {
  efectivo: 'Efectivo',
  debito: 'Débito',
  credito: 'Crédito',
  transferencia: 'Transferencia',
  mercadopago: 'Mercado Pago',
  otro: 'Otro',
}

export interface Venta {
  id: string
  numero: number
  caja_id: string | null
  origen: 'mostrador' | 'pedido'
  pedido_id: string | null
  cliente_nombre: string | null
  subtotal: number
  descuento: number
  total: number
  medio_pago: string
  estado: 'emitida' | 'anulada'
  motivo_anulacion: string | null
  anulada_en: string | null
  creado_en: string
  items: { id: string; producto_id: string | null; servicio_id: string | null; descripcion: string; cantidad: number; precio_unitario: number; subtotal: number }[]
  vendedor: { nombre: string | null; email: string | null } | null
}

export const numeroComprobante = (n: number) => String(n).padStart(8, '0')
