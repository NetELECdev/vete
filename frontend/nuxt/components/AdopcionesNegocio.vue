<script setup lang="ts">
const props = defineProps<{ prestadorId: string; puedeGestionar: boolean; puedeBorrar: boolean }>()
const emit = defineEmits<{ pendientes: [n: number] }>()

const api = useApi()
const { subirFotoAdopcion } = useArchivos()
const vista = ref<'activas' | 'adoptadas'>('activas')
const lista = ref<Adopcion[] | null>(null)
const error = ref('')
const abierta = ref<string | null>(null)
const editando = ref<'nuevo' | string | null>(null)
const guardando = ref(false)
const errorForm = ref('')
const subiendo = ref(false)
const solicitudes = ref<SolicitudAdopcion[]>([])
const cargandoSol = ref(false)
const confirmarEntrega = ref<string | null>(null)
const respuesta = ref('')
const base = computed(() => `/prestadores/${props.prestadorId}/adopciones`)

const vacio = () => ({
  nombre: '',
  especie: 'perro',
  sexo: 'desconocido',
  tamano: '' as string,
  fecha_nacimiento: '',
  castrada: false,
  vacunada: false,
  desparasitada: false,
  descripcion: '',
  requisitos: '',
  estado: 'disponible',
})
const b = reactive(vacio())

async function cargar() {
  error.value = ''
  try {
    lista.value = await api.get<Adopcion[]>(`${base.value}?vista=${vista.value}`)
    if (vista.value === 'activas') emit('pendientes', lista.value.reduce((t, a) => t + (a.solicitudes ?? 0), 0))
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
    lista.value = []
  }
}

function reemplazar(a: Adopcion) {
  if (!lista.value) return
  const i = lista.value.findIndex((x) => x.id === a.id)
  if (i >= 0) lista.value[i] = { ...lista.value[i], ...a }
  else lista.value.unshift({ ...a, solicitudes: 0 })
}

function editar(a?: Adopcion) {
  errorForm.value = ''
  Object.assign(b, vacio())
  if (a) {
    Object.assign(b, {
      nombre: a.nombre,
      especie: a.especie,
      sexo: a.sexo,
      tamano: a.tamano ?? '',
      fecha_nacimiento: a.fecha_nacimiento ?? '',
      castrada: a.castrada,
      vacunada: a.vacunada,
      desparasitada: a.desparasitada,
      descripcion: a.descripcion ?? '',
      requisitos: a.requisitos ?? '',
      estado: a.estado === 'adoptada' ? 'disponible' : a.estado,
    })
  }
  editando.value = a ? a.id : 'nuevo'
}

async function guardar() {
  guardando.value = true
  errorForm.value = ''
  const datos = { ...b, tamano: b.tamano || null, fecha_nacimiento: b.fecha_nacimiento || null }
  try {
    const nueva = editando.value === 'nuevo'
    const a = nueva ? await api.post<Adopcion>(base.value, datos) : await api.put<Adopcion>(`${base.value}/${editando.value}`, datos)
    reemplazar(a)
    editando.value = null
    if (nueva) await abrir(a.id)
  } catch (e) {
    errorForm.value = e instanceof Error ? e.message : 'No se pudo guardar'
  } finally {
    guardando.value = false
  }
}

async function borrarPublicacion(a: Adopcion) {
  if (!confirm(`¿Borrar la publicación de ${a.nombre}? Si hay solicitudes abiertas, les avisamos que se cerró.`)) return
  try {
    await api.pedir(`${base.value}/${a.id}`, { method: 'DELETE' })
    abierta.value = null
    editando.value = null
    await cargar()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo borrar'
  }
}

async function abrir(id: string) {
  if (abierta.value === id) {
    abierta.value = null
    return
  }
  abierta.value = id
  confirmarEntrega.value = null
  respuesta.value = ''
  solicitudes.value = []
  cargandoSol.value = true
  try {
    solicitudes.value = await api.get<SolicitudAdopcion[]>(`${base.value}/${id}/solicitudes`)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudieron cargar las solicitudes'
  } finally {
    cargandoSol.value = false
  }
}

async function subirFotos(a: Adopcion, ev: Event) {
  const input = ev.target as HTMLInputElement
  const archivos = Array.from(input.files ?? [])
  input.value = ''
  subiendo.value = true
  error.value = ''
  try {
    for (const archivo of archivos) reemplazar(await subirFotoAdopcion(archivo, props.prestadorId, a.id))
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo subir la foto'
  } finally {
    subiendo.value = false
  }
}

async function quitarFoto(a: Adopcion, i: number) {
  const ruta = a.fotos_ruta?.[i]
  if (!ruta) return
  try {
    reemplazar(await api.pedir<Adopcion>(`${base.value}/${a.id}/fotos?ruta=${encodeURIComponent(ruta)}`, { method: 'DELETE' }))
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo quitar la foto'
  }
}

async function responder(a: Adopcion, s: SolicitudAdopcion, estado: 'en_charla' | 'rechazada') {
  try {
    await api.post(`${base.value}/${a.id}/solicitudes/${s.id}`, { estado, respuesta: respuesta.value.trim() || null })
    respuesta.value = ''
    abierta.value = null
    await abrir(a.id)
    await cargar()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo responder'
  }
}

async function entregar(a: Adopcion, s: SolicitudAdopcion) {
  try {
    await api.post(`${base.value}/${a.id}/entregar`, { solicitud_id: s.id })
    confirmarEntrega.value = null
    abierta.value = null
    await cargar()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo registrar la adopción'
  }
}

watch(vista, () => {
  abierta.value = null
  editando.value = null
  cargar()
})
onMounted(cargar)
</script>

<template>
  <section class="formulario">
    <div class="fila cabecera">
      <div class="selector">
        <button type="button" :class="{ activa: vista === 'activas' }" @click="vista = 'activas'">En adopción</button>
        <button type="button" :class="{ activa: vista === 'adoptadas' }" @click="vista = 'adoptadas'">Adoptadas</button>
      </div>
      <button v-if="puedeGestionar && vista === 'activas' && editando === null" class="boton" type="button" @click="editar()">
        Publicar mascota
      </button>
    </div>
    <p v-if="error" class="mensaje error">{{ error }}</p>

    <form v-if="editando === 'nuevo'" class="tarjeta formulario" @submit.prevent="guardar">
      <AdopcionEditor :b="b" />
      <p v-if="errorForm" class="mensaje error">{{ errorForm }}</p>
      <p class="mensaje">Las fotos se suben después de guardar.</p>
      <div class="fila">
        <button class="boton" type="submit" :disabled="guardando">{{ guardando ? 'Guardando…' : 'Publicar' }}</button>
        <button class="boton secundario" type="button" @click="editando = null">Cancelar</button>
      </div>
    </form>

    <p v-if="!lista" class="mensaje">Cargando…</p>
    <p v-else-if="!lista.length && editando !== 'nuevo'" class="mensaje">
      {{ vista === 'activas' ? 'Todavía no publicaste mascotas en adopción.' : 'Todavía no hay adopciones registradas.' }}
    </p>

    <article v-for="a in lista ?? []" :key="a.id" class="tarjeta publicacion">
      <button class="resumen" type="button" @click="abrir(a.id)">
        <img v-if="a.fotos[0]" :src="a.fotos[0]" alt="" />
        <span v-else class="sin-foto" aria-hidden="true"><Icono :nombre="ICONO_ESPECIE[a.especie] ?? 'paw'" /></span>
        <span class="texto">
          <strong>{{ a.nombre }}</strong>
          <small>{{ resumenAdopcion(a) }}</small>
          <small v-if="a.estado === 'adoptada' && a.adoptada_en">Adoptada el {{ fechaCorta(a.adoptada_en) }}</small>
        </span>
        <span class="etiquetas">
          <span class="etiqueta" :data-estado="a.estado === 'disponible' || a.estado === 'adoptada' ? 'aprobado' : 'pendiente'">
            {{ ESTADOS_ADOPCION[a.estado] }}
          </span>
          <span v-if="a.solicitudes" class="contador">{{ a.solicitudes }} solicitud{{ a.solicitudes === 1 ? '' : 'es' }}</span>
        </span>
      </button>

      <div v-if="abierta === a.id" class="detalle">
        <form v-if="editando === a.id" class="formulario" @submit.prevent="guardar">
          <AdopcionEditor :b="b" con-estado />
          <p v-if="errorForm" class="mensaje error">{{ errorForm }}</p>
          <div class="fila">
            <button class="boton" type="submit" :disabled="guardando">{{ guardando ? 'Guardando…' : 'Guardar' }}</button>
            <button class="boton secundario" type="button" @click="editando = null">Cancelar</button>
            <button v-if="puedeBorrar" class="enlace peligro" type="button" @click="borrarPublicacion(a)">Borrar publicación</button>
          </div>
        </form>
        <template v-else-if="a.estado !== 'adoptada'">
          <div class="fila acciones">
            <button v-if="puedeGestionar" class="boton secundario" type="button" @click="editar(a)">Editar datos</button>
            <NuxtLink v-if="a.estado !== 'pausada'" :to="`/adopciones/${a.id}`">Ver publicación</NuxtLink>
          </div>
          <div class="fotos">
            <figure v-for="(src, i) in a.fotos" :key="src">
              <img :src="src" alt="" />
              <button v-if="puedeGestionar" class="enlace" type="button" @click="quitarFoto(a, i)">Quitar</button>
            </figure>
            <label v-if="puedeGestionar && a.fotos.length < 6" class="subir">
              {{ subiendo ? 'Subiendo…' : '+ Fotos' }}
              <input type="file" accept="image/jpeg,image/png,image/webp" multiple hidden :disabled="subiendo" @change="subirFotos(a, $event)" />
            </label>
          </div>
        </template>

        <h3>Solicitudes</h3>
        <p v-if="cargandoSol" class="mensaje">Cargando…</p>
        <p v-else-if="!solicitudes.length" class="mensaje">Todavía no llegaron solicitudes.</p>
        <div v-for="s in solicitudes" :key="s.id" class="solicitud">
          <header>
            <strong>{{ s.persona?.nombre || s.persona?.email || 'Sin nombre' }}</strong>
            <span class="etiqueta" :data-estado="estadoSolicitudEtiqueta(s.estado)">{{ ESTADOS_SOLICITUD[s.estado] }}</span>
          </header>
          <small>
            {{ fechaCorta(s.creado_en) }} · {{ VIVIENDAS[s.vivienda] ?? s.vivienda }}{{ s.patio ? ' con patio' : '' }}{{ s.chicos ? ' · hay chicos' : '' }}
          </small>
          <p class="texto-largo">{{ s.mensaje }}</p>
          <small v-if="s.otras_mascotas">Otras mascotas: {{ s.otras_mascotas }}</small>
          <small>
            Contacto: {{ s.persona?.email }}<template v-if="s.telefono || s.persona?.telefono"> · {{ s.telefono || s.persona?.telefono }}</template>
          </small>
          <AntecedentesTutor v-if="s.antecedentes" :a="s.antecedentes" />
          <small v-else-if="['enviada', 'en_charla'].includes(s.estado) && !s.comparte_antecedentes">No eligió compartir sus antecedentes en Vete.</small>
          <small v-if="s.respuesta">Respuesta: "{{ s.respuesta }}"</small>
          <template v-if="puedeGestionar && a.estado !== 'adoptada' && ['enviada', 'en_charla'].includes(s.estado)">
            <input v-model="respuesta" class="respuesta" maxlength="500" placeholder="Mensaje para la persona (opcional)" />
            <div class="fila acciones">
              <button v-if="s.estado === 'enviada'" class="boton secundario" type="button" @click="responder(a, s, 'en_charla')">
                Pasar a charla
              </button>
              <template v-if="s.estado === 'en_charla'">
                <button v-if="confirmarEntrega !== s.id" class="boton" type="button" @click="confirmarEntrega = s.id">
                  Registrar adopción
                </button>
                <span v-else class="confirmar">
                  Se crea la ficha de {{ a.nombre }} a nombre de esta persona y se cierran las demás solicitudes.
                  <button class="boton" type="button" @click="entregar(a, s)">Confirmar</button>
                  <button class="enlace" type="button" @click="confirmarEntrega = null">Cancelar</button>
                </span>
              </template>
              <button class="enlace peligro" type="button" @click="responder(a, s, 'rechazada')">No avanzar</button>
            </div>
          </template>
        </div>
      </div>
    </article>
  </section>
</template>

<style scoped>
.cabecera {
  justify-content: space-between;
  align-items: center;
}
.selector {
  display: flex;
  gap: 0.25rem;
}
.selector button {
  border: 1px solid var(--borde);
  background: var(--superficie);
  color: var(--texto);
  padding: 0.35rem 0.8rem;
  border-radius: 999px;
  cursor: pointer;
}
.selector button.activa {
  background: var(--accion);
  color: var(--accion-texto);
}
.publicacion {
  display: grid;
  gap: 0.75rem;
}
.resumen {
  display: grid;
  grid-template-columns: 64px 1fr auto;
  gap: 0.75rem;
  align-items: center;
  width: 100%;
  border: 0;
  background: none;
  padding: 0;
  text-align: left;
  color: inherit;
  font: inherit;
  cursor: pointer;
}
.resumen img,
.sin-foto {
  width: 64px;
  height: 64px;
  object-fit: cover;
  border-radius: var(--radio-control);
  background: var(--acento-suave);
}
.sin-foto {
  display: grid;
  place-items: center;
  font-size: 2rem;
}
.texto {
  display: grid;
}
.texto small {
  color: var(--texto-suave);
}
.etiquetas {
  display: grid;
  gap: 0.25rem;
  justify-items: end;
}
.contador {
  font-size: 0.8rem;
  color: var(--aviso);
  font-weight: 600;
}
.detalle {
  display: grid;
  gap: 0.75rem;
  border-top: 1px solid var(--borde);
  padding-top: 0.75rem;
}
.acciones {
  align-items: center;
  flex-wrap: wrap;
}
.acciones a {
  color: var(--accion);
}
.fotos {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}
.fotos figure {
  margin: 0;
  display: grid;
  justify-items: center;
}
.fotos img {
  width: 90px;
  height: 90px;
  object-fit: cover;
  border-radius: var(--radio-control);
}
.subir {
  display: grid;
  place-items: center;
  width: 90px;
  height: 90px;
  border: 2px dashed var(--borde);
  border-radius: var(--radio-control);
  color: var(--accion);
  cursor: pointer;
}
h3 {
  margin: 0;
  font-size: 0.95rem;
}
.solicitud {
  display: grid;
  gap: 0.25rem;
  padding: 0.6rem;
  border: 1px solid var(--borde);
  border-radius: var(--radio-control);
}
.solicitud header {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
}
.solicitud small {
  color: var(--texto-suave);
}
.texto-largo {
  white-space: pre-line;
  margin: 0.25rem 0;
}
.respuesta {
  padding: 0.4rem 0.6rem;
  border: 1px solid var(--borde);
  border-radius: var(--radio-control);
  font: inherit;
}
.peligro {
  color: var(--peligro);
}
.confirmar {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  align-items: center;
  font-size: 0.9rem;
}
</style>
