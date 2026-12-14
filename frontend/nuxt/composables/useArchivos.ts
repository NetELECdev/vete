export interface Adjunto {
  id: string
  atencion_id: string | null
  tipo: string
  nombre: string
  mime: string | null
  bytes: number | null
  creado_en: string
  url: string | null
  mio: boolean
}

export const TIPOS_ADJUNTO: Record<string, string> = {
  estudio: 'Estudio',
  resultado: 'Resultado',
  receta: 'Receta',
  foto: 'Foto',
  factura: 'Factura',
  otro: 'Otro',
}

const MAX_BYTES = 10 * 1024 * 1024
const ACEPTADOS = ['image/jpeg', 'image/png', 'image/webp', 'application/pdf']

async function achicar(archivo: File, lado: number): Promise<Blob> {
  if (!archivo.type.startsWith('image/')) return archivo
  const imagen = await createImageBitmap(archivo).catch(() => null)
  if (!imagen) return archivo
  const escala = Math.min(1, lado / Math.max(imagen.width, imagen.height))
  const lienzo = document.createElement('canvas')
  lienzo.width = Math.round(imagen.width * escala)
  lienzo.height = Math.round(imagen.height * escala)
  lienzo.getContext('2d')?.drawImage(imagen, 0, 0, lienzo.width, lienzo.height)
  const blob = await new Promise<Blob | null>((ok) => lienzo.toBlob(ok, 'image/jpeg', 0.85))
  return blob && blob.size < archivo.size ? blob : archivo
}

export function useArchivos() {
  const api = useApi()

  async function subir(archivo: File, o: { mascotaId: string; destino: 'foto' | 'adjunto'; prestadorId?: string | null }) {
    if (!ACEPTADOS.includes(archivo.type)) throw new Error('Solo se pueden subir fotos (JPG, PNG, WebP) o PDF')
    const blob = await achicar(archivo, o.destino === 'foto' ? 900 : 2000)
    if (blob.size > MAX_BYTES) throw new Error('El archivo pesa más de 10 MB')
    const pedido = await api.post<{ ruta: string; url: string }>('/archivos/subida', {
      mascota_id: o.mascotaId,
      destino: o.destino,
      prestador_id: o.prestadorId ?? null,
      mime: blob.type,
      bytes: blob.size,
    })
    const cuerpo = new FormData()
    cuerpo.append('cacheControl', '3600')
    cuerpo.append('', blob)
    const res = await fetch(pedido.url, { method: 'PUT', body: cuerpo }).catch(() => null)
    if (!res || !res.ok) throw new Error('No se pudo subir el archivo. Probá de nuevo')
    return pedido.ruta
  }

  async function cambiarFoto(archivo: File, mascotaId: string, prestadorId?: string | null) {
    const ruta = await subir(archivo, { mascotaId, destino: 'foto', prestadorId })
    await api.post(`/archivos/mascotas/${mascotaId}/foto`, { ruta, nombre: 'foto', prestador_id: prestadorId ?? null })
  }

  async function adjuntar(
    archivo: File,
    o: { mascotaId: string; prestadorId?: string | null; atencionId?: string | null; nombre: string; tipo: string },
  ) {
    const ruta = await subir(archivo, { mascotaId: o.mascotaId, destino: 'adjunto', prestadorId: o.prestadorId })
    return api.post<Adjunto>(`/archivos/mascotas/${o.mascotaId}/adjuntos`, {
      ruta,
      nombre: o.nombre,
      tipo: o.tipo,
      prestador_id: o.prestadorId ?? null,
      atencion_id: o.atencionId ?? null,
    })
  }

  async function borrarAdjunto(id: string, prestadorId?: string | null) {
    const q = prestadorId ? `?prestador_id=${prestadorId}` : ''
    await api.pedir(`/archivos/adjuntos/${id}${q}`, { method: 'DELETE' })
  }

  async function subirFotoChat(archivo: File, tipo: string, id: string) {
    if (!archivo.type.startsWith('image/') || !ACEPTADOS.includes(archivo.type)) throw new Error('Solo se pueden mandar fotos (JPG, PNG o WebP)')
    const blob = await achicar(archivo, 1600)
    if (blob.size > MAX_BYTES) throw new Error('La foto pesa más de 10 MB')
    const pedido = await api.post<{ ruta: string; url: string }>(`/chats/${tipo}/${id}/subida`, { mime: blob.type, bytes: blob.size })
    const cuerpo = new FormData()
    cuerpo.append('cacheControl', '3600')
    cuerpo.append('', blob)
    const res = await fetch(pedido.url, { method: 'PUT', body: cuerpo }).catch(() => null)
    if (!res || !res.ok) throw new Error('No se pudo subir la foto. Probá de nuevo')
    return pedido.ruta
  }

  async function subirFotoAdopcion(archivo: File, prestadorId: string, adopcionId: string) {
    if (!archivo.type.startsWith('image/') || !ACEPTADOS.includes(archivo.type)) throw new Error('Solo se pueden subir fotos (JPG, PNG o WebP)')
    const blob = await achicar(archivo, 1400)
    if (blob.size > MAX_BYTES) throw new Error('La foto pesa más de 10 MB')
    const base = `/prestadores/${prestadorId}/adopciones/${adopcionId}/fotos`
    const pedido = await api.post<{ ruta: string; url: string }>(`${base}/subida`, { mime: blob.type, bytes: blob.size })
    const cuerpo = new FormData()
    cuerpo.append('cacheControl', '3600')
    cuerpo.append('', blob)
    const res = await fetch(pedido.url, { method: 'PUT', body: cuerpo }).catch(() => null)
    if (!res || !res.ok) throw new Error('No se pudo subir la foto. Probá de nuevo')
    return api.post<Adopcion>(base, { ruta: pedido.ruta })
  }

  async function subirFotoCampana(archivo: File, prestadorId: string, campanaId: string) {
    if (!archivo.type.startsWith('image/') || !ACEPTADOS.includes(archivo.type)) throw new Error('Solo se pueden subir fotos (JPG, PNG o WebP)')
    const blob = await achicar(archivo, 1400)
    if (blob.size > MAX_BYTES) throw new Error('La foto pesa más de 10 MB')
    const base = `/prestadores/${prestadorId}/campanas/${campanaId}/foto`
    const pedido = await api.post<{ ruta: string; url: string }>(`${base}/subida`, { mime: blob.type, bytes: blob.size })
    const cuerpo = new FormData()
    cuerpo.append('cacheControl', '3600')
    cuerpo.append('', blob)
    const res = await fetch(pedido.url, { method: 'PUT', body: cuerpo }).catch(() => null)
    if (!res || !res.ok) throw new Error('No se pudo subir la foto. Probá de nuevo')
    return api.post<Campana>(base, { ruta: pedido.ruta })
  }

  async function subirFotoContenido(archivo: File, base: string) {
    if (!archivo.type.startsWith('image/') || !ACEPTADOS.includes(archivo.type)) throw new Error('Solo se pueden subir fotos (JPG, PNG o WebP)')
    const blob = await achicar(archivo, 1600)
    if (blob.size > MAX_BYTES) throw new Error('La foto pesa más de 10 MB')
    const pedido = await api.post<{ ruta: string; url: string }>(`${base}/foto/subida`, { mime: blob.type, bytes: blob.size })
    const cuerpo = new FormData()
    cuerpo.append('cacheControl', '3600')
    cuerpo.append('', blob)
    const res = await fetch(pedido.url, { method: 'PUT', body: cuerpo }).catch(() => null)
    if (!res || !res.ok) throw new Error('No se pudo subir la foto. Probá de nuevo')
    return api.post<Contenido>(`${base}/foto`, { ruta: pedido.ruta })
  }

  async function subirFotoPerdida(archivo: File, perdidaId: string) {
    if (!archivo.type.startsWith('image/') || !ACEPTADOS.includes(archivo.type)) throw new Error('Solo se pueden subir fotos (JPG, PNG o WebP)')
    const blob = await achicar(archivo, 1400)
    if (blob.size > MAX_BYTES) throw new Error('La foto pesa más de 10 MB')
    const base = `/perdidas/${perdidaId}/fotos`
    const pedido = await api.post<{ ruta: string; url: string }>(`${base}/subida`, { mime: blob.type, bytes: blob.size })
    const cuerpo = new FormData()
    cuerpo.append('cacheControl', '3600')
    cuerpo.append('', blob)
    const res = await fetch(pedido.url, { method: 'PUT', body: cuerpo }).catch(() => null)
    if (!res || !res.ok) throw new Error('No se pudo subir la foto. Probá de nuevo')
    return api.post<AvisoPerdida>(base, { ruta: pedido.ruta })
  }
  return { cambiarFoto, adjuntar, borrarAdjunto, subirFotoChat, subirFotoAdopcion, subirFotoCampana, subirFotoContenido, subirFotoPerdida }
}
