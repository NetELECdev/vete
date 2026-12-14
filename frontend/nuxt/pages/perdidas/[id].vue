<script setup lang="ts">
const route = useRoute()
const api = useApi()
const sesion = useSesion()
const archivos = useArchivos()
const id = String(route.params.id)

const aviso = ref<AvisoPerdida | null>(null)
const mio = ref<MiAviso | null>(null)
const esAdmin = ref(false)
const conSesion = ref(false)
const error = ref('')
const aviso_ok = ref('')
const fotoGrande = ref(0)
const contacto = reactive({ mensaje: '', telefono: '' })
const enviando = ref(false)
const enviado = ref(false)
const subiendo = ref(false)
const confirmarBorrar = ref(false)
const motivo = ref('')
const nuevo = computed(() => route.query.nuevo === '1')

useHead(() => ({ title: aviso.value ? `${tituloAviso(aviso.value)} · Vete` : 'Aviso · Vete' }))

const visible = computed(() => mio.value ?? aviso.value)
const textoCompartir = computed(() => (visible.value ? `${tituloAviso(visible.value)} en ${visible.value.zona}. ¿La viste?` : ''))

async function cargar() {
  error.value = ''
  conSesion.value = !!sesion.leer()
  try {
    aviso.value = await api.get<AvisoPerdida>(`/publico/perdidas/${id}`)
  } catch (e) {
    aviso.value = null
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
  }
  if (!conSesion.value) return
  try {
    const yo = sesion.yo.value ?? (await api.cargarYo())
    esAdmin.value = yo.usuario.rol === 'admin'
    const mios = await api.get<MiAviso[]>('/mis-perdidas')
    mio.value = mios.find((a) => a.id === id) ?? null
    if (!aviso.value && esAdmin.value) {
      aviso.value = await api.get<AvisoPerdida>(`/admin/perdidas/${id}`)
      error.value = ''
    }
    if (mio.value) error.value = ''
  } catch {
    /* sin datos extra */
  }
}

async function escribir() {
  enviando.value = true
  error.value = ''
  try {
    await api.post(`/perdidas/${id}/contactar`, { mensaje: contacto.mensaje, telefono: contacto.telefono || null })
    enviado.value = true
    contacto.mensaje = ''
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo enviar'
  } finally {
    enviando.value = false
  }
}

async function compartir() {
  const url = location.href.split('?')[0]!
  if (navigator.share) {
    await navigator.share({ title: 'Vete', text: textoCompartir.value, url }).catch(() => {})
    return
  }
  await navigator.clipboard?.writeText(`${textoCompartir.value} ${url}`).catch(() => {})
  aviso_ok.value = 'Copiamos el link. Pegalo en tus grupos.'
}

async function reportar() {
  try {
    await api.post(`/perdidas/${id}/reportar`)
    aviso_ok.value = 'Gracias. Lo va a revisar el equipo de Vete.'
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo reportar'
  }
}

async function subirFoto(e: Event) {
  const input = e.target as HTMLInputElement
  const archivo = input.files?.[0]
  input.value = ''
  if (!archivo) return
  subiendo.value = true
  error.value = ''
  try {
    const r = await archivos.subirFotoPerdida(archivo, id)
    if (mio.value) mio.value = { ...mio.value, fotos: r.fotos }
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'No se pudo subir la foto'
  } finally {
    subiendo.value = false
  }
}

async function quitarFoto(i: number) {
  try {
    const r = await api.pedir<AvisoPerdida>(`/perdidas/${id}/fotos?indice=${i}`, { method: 'DELETE' })
    if (mio.value) mio.value = { ...mio.value, fotos: r.fotos }
    fotoGrande.value = 0
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo quitar'
  }
}

async function cambiarEstado(estado: 'activa' | 'resuelta') {
  try {
    const r = await api.post<AvisoPerdida>(`/perdidas/${id}/estado`, { estado })
    if (mio.value) mio.value = { ...mio.value, estado: r.estado }
    aviso_ok.value = estado === 'resuelta' ? '¡Qué bueno! El aviso ya no aparece en la lista.' : 'El aviso volvió a estar activo.'
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cambiar'
  }
}

async function borrarAviso() {
  try {
    await api.pedir(`/perdidas/${id}`, { method: 'DELETE' })
    await navigateTo('/inicio#perdidas', { replace: true })
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo borrar'
  }
}

async function moderar(ocultar: boolean) {
  try {
    await api.post(`/admin/perdidas/${id}/moderar`, { ocultar, motivo: motivo.value || null })
    aviso.value = await api.get<AvisoPerdida>(`/admin/perdidas/${id}`)
    aviso_ok.value = ocultar ? 'Aviso ocultado.' : 'Aviso visible de nuevo.'
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo moderar'
  }
}

onMounted(cargar)
</script>

<template>
  <main class="pagina">
    <NuxtLink to="/perdidas" class="volver">← Perdidas y encontradas</NuxtLink>
    <p v-if="error && !visible" class="mensaje error">{{ error }}</p>
    <p v-else-if="!visible" class="mensaje">Cargando…</p>

    <template v-else>
      <p v-if="nuevo && mio" class="tarjeta ok">Publicaste el aviso. Sumá fotos y compartilo en tus grupos para que lo vea más gente.</p>
      <p v-if="visible.estado === 'resuelta'" class="tarjeta resuelta"><Icono nombre="circle-check" /> Este aviso está resuelto.</p>
      <p v-if="visible.estado === 'oculta'" class="tarjeta oculta">Este aviso está oculto por moderación{{ visible.oculta_motivo ? `: ${visible.oculta_motivo}` : '' }}.</p>

      <div class="galeria">
        <img v-if="visible.fotos.length" :src="visible.fotos[fotoGrande] ?? visible.fotos[0]" alt="Foto de la mascota" class="grande" />
        <div v-else class="sin-foto" aria-hidden="true"><Icono :nombre="ICONO_ESPECIE[visible.especie] ?? 'paw'" /></div>
        <div v-if="visible.fotos.length > 1" class="miniaturas">
          <button v-for="(u, i) in visible.fotos" :key="u" type="button" :class="{ activa: i === fotoGrande }" @click="fotoGrande = i">
            <img :src="u" alt="" />
          </button>
        </div>
      </div>

      <span class="etiqueta" :data-tipo="visible.tipo">{{ TIPOS_AVISO[visible.tipo] }}</span>
      <h1>{{ tituloAviso(visible) }}</h1>
      <p class="datos">
        {{ ESPECIES[visible.especie] }}
        <template v-if="visible.sexo !== 'desconocido'"> · {{ visible.sexo === 'macho' ? 'Macho' : 'Hembra' }}</template>
        <template v-if="visible.tamano"> · {{ TAMANOS_AVISO[visible.tamano] }}</template>
        <template v-if="visible.color"> · {{ visible.color }}</template>
      </p>
      <p class="datos"><Icono nombre="map-pin" /> {{ visible.zona }} · {{ visible.tipo === 'perdida' ? 'Se perdió el' : 'Encontrada el' }} {{ fechaAviso(visible.ocurrido_el) }}</p>
      <p class="descripcion">{{ visible.descripcion }}</p>
      <p v-if="visible.es_prueba" class="mensaje nota">Aviso de prueba: no es una mascota real.</p>

      <ClientOnly v-if="visible.lat != null && visible.lng != null">
        <MapaPerdidas :punto="{ lat: visible.lat, lng: visible.lng! }" alto="220px" />
        <p class="mensaje nota">El círculo marca el lugar aproximado.</p>
      </ClientOnly>

      <p v-if="aviso_ok" class="mensaje ok">{{ aviso_ok }}</p>
      <p v-if="error" class="mensaje error">{{ error }}</p>

      <!-- Panel de quien publicó -->
      <section v-if="mio" class="tarjeta formulario">
        <h2>Tu aviso</h2>
        <div class="fotos-mias">
          <div v-for="(u, i) in mio.fotos" :key="u" class="foto-mia">
            <img :src="u" alt="" />
            <button class="enlace" type="button" @click="quitarFoto(i)">Quitar</button>
          </div>
          <label v-if="mio.fotos.length < 4" class="boton secundario subir">
            {{ subiendo ? 'Subiendo…' : '＋ Foto' }}
            <input type="file" accept="image/jpeg,image/png,image/webp" hidden :disabled="subiendo" @change="subirFoto" />
          </label>
        </div>
        <div class="botones">
          <button class="boton secundario" type="button" @click="compartir">Compartir</button>
          <NuxtLink class="boton secundario" :to="`/perdidas/publicar?editar=${id}`">Editar</NuxtLink>
          <button v-if="mio.estado === 'activa'" class="boton" type="button" @click="cambiarEstado('resuelta')">
            {{ mio.tipo === 'perdida' ? '¡Apareció!' : 'Ya volvió con su familia' }}
          </button>
          <button v-else-if="mio.estado === 'resuelta'" class="boton secundario" type="button" @click="cambiarEstado('activa')">Reactivar</button>
        </div>
        <h3>Mensajes ({{ mio.contactos.length }})</h3>
        <p v-if="!mio.contactos.length" class="mensaje nota">Cuando alguien te escriba lo vas a ver acá y te llega por email.</p>
        <article v-for="c in mio.contactos" :key="c.id" class="contacto">
          <strong>{{ c.autor?.nombre ?? 'Alguien' }}</strong>
          <small>{{ new Date(c.creado_en).toLocaleString('es-AR', { dateStyle: 'short', timeStyle: 'short' }) }}</small>
          <p>{{ c.mensaje }}</p>
          <small>
            <a v-if="c.autor?.email" :href="`mailto:${c.autor.email}`">{{ c.autor.email }}</a>
            <template v-if="c.telefono"> · <a :href="`tel:${c.telefono}`">{{ c.telefono }}</a></template>
          </small>
        </article>
        <div class="borrar">
          <button v-if="!confirmarBorrar" class="enlace peligro" type="button" @click="confirmarBorrar = true">Borrar aviso</button>
          <template v-else>
            <span>¿Seguro? Se borran también las fotos y los mensajes.</span>
            <button class="boton peligro-fondo" type="button" @click="borrarAviso">Sí, borrar</button>
            <button class="enlace" type="button" @click="confirmarBorrar = false">No</button>
          </template>
        </div>
      </section>

      <!-- Contacto para el resto -->
      <section v-else-if="visible.estado === 'activa'" class="tarjeta formulario">
        <h2>{{ visible.tipo === 'perdida' ? '¿La viste?' : '¿Es tuya o sabés de quién es?' }}</h2>
        <div v-if="visible.telefono" class="botones">
          <a class="boton" :href="`tel:${visible.telefono}`">Llamar</a>
          <a class="boton secundario" :href="linkWhatsapp(visible.telefono, `Hola, te escribo por el aviso de Vete: ${tituloAviso(visible)}`)" target="_blank" rel="noopener">WhatsApp</a>
        </div>
        <template v-if="conSesion">
          <p v-if="enviado" class="mensaje ok">Listo, le mandamos tu mensaje por email.</p>
          <form v-else class="formulario" @submit.prevent="escribir">
            <label class="campo">
              Mensaje
              <textarea v-model="contacto.mensaje" rows="3" maxlength="1000" required placeholder="Contá dónde y cuándo la viste, o cómo te puede contactar." />
            </label>
            <label class="campo">
              Tu teléfono (opcional)
              <input v-model="contacto.telefono" type="tel" maxlength="30" />
            </label>
            <small class="nota">Le compartimos tu nombre y tu email para que te responda.</small>
            <button class="boton" type="submit" :disabled="enviando">{{ enviando ? 'Enviando…' : 'Enviar mensaje' }}</button>
          </form>
        </template>
        <p v-else class="mensaje">
          <NuxtLink :to="{ path: '/ingresar', query: { volver: `/perdidas/${id}` } }">Ingresá</NuxtLink> para mandarle un mensaje.
        </p>
        <div class="botones">
          <button class="boton secundario" type="button" @click="compartir">Compartir aviso</button>
          <button v-if="conSesion" class="enlace" type="button" @click="reportar">Reportar</button>
        </div>
      </section>

      <section v-if="esAdmin && !mio" class="tarjeta formulario admin">
        <h2>Moderación</h2>
        <small v-if="visible.reportes">Reportes: {{ visible.reportes }}</small>
        <template v-if="visible.estado !== 'oculta'">
          <label class="campo">
            Motivo (lo ve quien publicó)
            <input v-model="motivo" maxlength="300" />
          </label>
          <button class="boton secundario" type="button" @click="moderar(true)">Ocultar aviso</button>
        </template>
        <button v-else class="boton secundario" type="button" @click="moderar(false)">Volver a mostrar</button>
      </section>
    </template>
  </main>
</template>

<style scoped>
.volver {
  display: inline-block;
  margin-bottom: 0.75rem;
  color: var(--accion);
}
.ok {
  border-left: 4px solid var(--exito);
}
.resuelta {
  border-left: 4px solid var(--exito);
  font-weight: 600;
}
.oculta {
  border-left: 4px solid var(--peligro);
}
.galeria {
  display: grid;
  gap: 0.5rem;
  margin: 0.75rem 0;
}
.grande,
.sin-foto {
  width: 100%;
  max-height: 380px;
  aspect-ratio: 4 / 3;
  object-fit: cover;
  border-radius: var(--radio);
}
.sin-foto {
  display: grid;
  place-items: center;
  font-size: 5rem;
  background: var(--acento-suave);
}
.miniaturas {
  display: flex;
  gap: 0.4rem;
}
.miniaturas button {
  padding: 0;
  border: 2px solid transparent;
  border-radius: 6px;
  background: none;
  cursor: pointer;
}
.miniaturas button.activa {
  border-color: var(--accion);
}
.miniaturas img {
  width: 56px;
  height: 56px;
  object-fit: cover;
  border-radius: 4px;
  display: block;
}
.etiqueta[data-tipo='perdida'] {
  background: var(--chip-mal-bg);
  color: var(--chip-mal-texto);
}
h1 {
  margin: 0.4rem 0 0.25rem;
}
.datos {
  margin: 0.2rem 0;
  color: var(--texto-suave);
}
.descripcion {
  white-space: pre-line;
  line-height: 1.5;
}
.nota {
  color: var(--texto-suave);
  font-size: 0.85rem;
}
section {
  margin-top: 1rem;
}
section h2 {
  margin: 0;
  font-size: 1.1rem;
}
section h3 {
  margin: 0.5rem 0 0;
  font-size: 1rem;
}
.botones {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  align-items: center;
}
.fotos-mias {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}
.foto-mia {
  display: grid;
  justify-items: center;
  gap: 0.2rem;
}
.foto-mia img {
  width: 80px;
  height: 80px;
  object-fit: cover;
  border-radius: var(--radio-control);
}
.subir {
  width: 80px;
  height: 80px;
  display: grid;
  place-items: center;
  padding: 0;
}
.contacto {
  display: grid;
  gap: 0.15rem;
  padding: 0.6rem 0;
  border-top: 1px solid var(--borde);
}
.contacto p {
  margin: 0.2rem 0;
  white-space: pre-line;
}
.contacto small {
  color: var(--texto-suave);
}
.borrar {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
  align-items: center;
  font-size: 0.9rem;
}
.peligro {
  color: var(--peligro);
}
.peligro-fondo {
  background: var(--peligro);
}
</style>
