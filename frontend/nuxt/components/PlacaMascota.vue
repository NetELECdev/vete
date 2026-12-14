<script setup lang="ts">
const props = defineProps<{ mascotaId: string; nombreMascota: string; soyTitular: boolean }>()

const api = useApi()
const placa = ref<Placa | null>(null)
const hallazgos = ref<Hallazgo[]>([])
const cargado = ref(false)
const guardando = ref(false)
const error = ref('')
const ok = ref('')
const qr = ref('')
const confirmarCodigo = ref(false)
const f = reactive({ activa: true, mensaje: '', mostrar_telefono: false, telefono: '', mostrar_salud: true })

const link = computed(() => (placa.value && import.meta.client ? `${location.origin}/q/${placa.value.codigo}` : ''))

function aplicar(r: { placa: Placa | null; hallazgos: Hallazgo[] }) {
  placa.value = r.placa
  hallazgos.value = r.hallazgos
  if (r.placa) {
    Object.assign(f, {
      activa: r.placa.activa,
      mensaje: r.placa.mensaje ?? '',
      mostrar_telefono: r.placa.mostrar_telefono,
      telefono: r.placa.telefono ?? '',
      mostrar_salud: r.placa.mostrar_salud,
    })
  }
}

async function dibujarQr() {
  if (!link.value) {
    qr.value = ''
    return
  }
  const QRCode = (await import('qrcode')).default
  qr.value = await QRCode.toDataURL(link.value, { width: 480, margin: 1, errorCorrectionLevel: 'M', color: { dark: '#1D2A17', light: '#FFFFFF' } })
}

async function guardar() {
  error.value = ''
  ok.value = ''
  guardando.value = true
  try {
    aplicar(
      await api.put(`/mis-mascotas/${props.mascotaId}/placa`, {
        activa: f.activa,
        mensaje: f.mensaje || null,
        mostrar_telefono: f.mostrar_telefono,
        telefono: f.telefono || null,
        mostrar_salud: f.mostrar_salud,
      }),
    )
    ok.value = 'Guardado.'
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo guardar'
  } finally {
    guardando.value = false
  }
}

async function nuevoCodigo() {
  confirmarCodigo.value = false
  try {
    aplicar(await api.post(`/mis-mascotas/${props.mascotaId}/placa/nuevo-codigo`))
    ok.value = 'Listo: el QR anterior dejó de funcionar. Imprimí el nuevo.'
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cambiar'
  }
}

function cargarImagen(src: string) {
  return new Promise<HTMLImageElement>((resolve, reject) => {
    const img = new Image()
    img.onload = () => resolve(img)
    img.onerror = reject
    img.src = src
  })
}

async function descargar() {
  if (!qr.value || !placa.value) return
  const c = document.createElement('canvas')
  c.width = 600
  c.height = 780
  const g = c.getContext('2d')!
  g.fillStyle = '#FFFFFF'
  g.fillRect(0, 0, c.width, c.height)
  g.fillStyle = '#274E13'
  g.fillRect(0, 0, c.width, 110)
  g.fillStyle = '#F4F9EF'
  g.textAlign = 'center'
  g.font = 'bold 44px Arial, sans-serif'
  g.fillText(props.nombreMascota.slice(0, 22), 300, 72)
  g.drawImage(await cargarImagen(qr.value), 60, 140, 480, 480)
  g.fillStyle = '#1D2A17'
  g.font = 'bold 32px Arial, sans-serif'
  g.fillText('Si me encontrás, escaneame', 300, 680)
  g.font = '24px Arial, sans-serif'
  g.fillStyle = '#4A5A43'
  g.fillText(`Vete · código ${placa.value.codigo}`, 300, 728)
  const a = document.createElement('a')
  a.href = c.toDataURL('image/png')
  a.download = `chapita-${props.nombreMascota.toLowerCase().replace(/[^a-z0-9]+/g, '-')}.png`
  a.click()
}

watch(link, dibujarQr)

onMounted(async () => {
  try {
    aplicar(await api.get(`/mis-mascotas/${props.mascotaId}/placa`))
    await dibujarQr()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
  } finally {
    cargado.value = true
  }
})
</script>

<template>
  <section class="formulario">
    <p class="mensaje">
      Con la chapita QR, quien encuentre a {{ nombreMascota }} escanea el código con el celular, ve cómo avisarte y te llega un email al instante.
      No necesita tener Vete.
    </p>
    <p v-if="!cargado" class="mensaje">Cargando…</p>

    <template v-else>
      <div v-if="placa" class="tarjeta qr">
        <img v-if="qr" :src="qr" :alt="`Código QR de la chapita de ${nombreMascota}`" width="200" height="200" />
        <div class="qr-datos">
          <strong>Código {{ placa.codigo }}</strong>
          <span :class="placa.activa ? 'activa' : 'pausada'">{{ placa.activa ? 'Activa' : 'Pausada: el QR muestra que no está activa' }}</span>
          <a :href="link" target="_blank" rel="noopener">Ver cómo la ven</a>
          <button class="boton" type="button" @click="descargar">Descargar para imprimir</button>
          <small>Imprimila en papel autoadhesivo y forrala, o llevá la imagen a quien haga chapitas grabadas.</small>
        </div>
      </div>

      <form v-if="soyTitular" class="tarjeta formulario" @submit.prevent="guardar">
        <h3>{{ placa ? 'Qué se muestra al escanearla' : 'Activar la chapita' }}</h3>
        <label class="campo">
          Mensaje para quien la encuentre
          <textarea v-model="f.mensaje" rows="2" maxlength="300" placeholder="Ej.: Es muy miedoso, no lo persigas. ¡Gracias por avisar!" />
        </label>
        <label class="check">
          <input v-model="f.mostrar_telefono" type="checkbox" />
          Mostrar un teléfono para que me llamen o escriban por WhatsApp
        </label>
        <label v-if="f.mostrar_telefono" class="campo">
          Teléfono (lo ve cualquiera que escanee el QR)
          <input v-model="f.telefono" type="tel" maxlength="30" placeholder="+54 9 2625 123456" required />
        </label>
        <label class="check">
          <input v-model="f.mostrar_salud" type="checkbox" />
          Mostrar alergias y enfermedades crónicas cargadas (útil si necesita cuidados)
        </label>
        <label v-if="placa" class="check">
          <input v-model="f.activa" type="checkbox" />
          Chapita activa
        </label>
        <small class="nota">Nunca se muestran tu dirección, tu email ni la historia clínica.</small>
        <p v-if="error" class="mensaje error">{{ error }}</p>
        <p v-if="ok" class="mensaje ok">{{ ok }}</p>
        <button class="boton" type="submit" :disabled="guardando">{{ guardando ? 'Guardando…' : placa ? 'Guardar' : 'Activar chapita' }}</button>
        <div v-if="placa" class="cambiar">
          <button v-if="!confirmarCodigo" class="enlace" type="button" @click="confirmarCodigo = true">¿Perdiste la chapita? Cambiar el código</button>
          <template v-else>
            <span>El QR viejo deja de funcionar.</span>
            <button class="boton secundario" type="button" @click="nuevoCodigo">Cambiar código</button>
            <button class="enlace" type="button" @click="confirmarCodigo = false">No</button>
          </template>
        </div>
      </form>
      <p v-else-if="!placa" class="mensaje">Todavía no tiene chapita. La puede activar quien figura como titular.</p>

      <div v-if="hallazgos.length" class="formulario">
        <h3>Avisos de quienes la encontraron</h3>
        <article v-for="h in hallazgos" :key="h.id" class="tarjeta hallazgo">
          <strong>{{ h.nombre ?? 'Alguien' }}</strong>
          <small>{{ new Date(h.creado_en).toLocaleString('es-AR', { dateStyle: 'short', timeStyle: 'short' }) }}</small>
          <p>{{ h.mensaje }}</p>
          <small>
            <a v-if="h.telefono" :href="`tel:${h.telefono}`">{{ h.telefono }}</a>
            <template v-if="h.telefono && h.lat != null"> · </template>
            <a
              v-if="h.lat != null"
              :href="`https://www.openstreetmap.org/?mlat=${h.lat}&mlon=${h.lng}#map=17/${h.lat}/${h.lng}`"
              target="_blank"
              rel="noopener"
            >Ver dónde estaba</a>
          </small>
        </article>
      </div>
    </template>
  </section>
</template>

<style scoped>
.qr {
  display: flex;
  flex-wrap: wrap;
  gap: 1rem;
  align-items: center;
}
.qr img {
  border-radius: var(--radio-control);
  border: 1px solid var(--borde);
}
.qr-datos {
  display: grid;
  gap: 0.4rem;
  flex: 1;
  min-width: 180px;
}
.qr-datos a {
  color: var(--accion);
}
.activa {
  color: var(--exito);
}
.pausada {
  color: var(--peligro);
}
.qr-datos small,
.nota {
  color: var(--texto-suave);
  font-size: 0.85rem;
}
h3 {
  margin: 0;
  font-size: 1rem;
}
.check {
  display: flex;
  gap: 0.5rem;
  align-items: flex-start;
  font-size: 0.9rem;
}
.cambiar {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
  align-items: center;
  font-size: 0.9rem;
}
.hallazgo {
  display: grid;
  gap: 0.15rem;
}
.hallazgo p {
  margin: 0.2rem 0;
  white-space: pre-line;
}
.hallazgo small {
  color: var(--texto-suave);
}
.hallazgo a {
  color: var(--accion);
}
</style>
