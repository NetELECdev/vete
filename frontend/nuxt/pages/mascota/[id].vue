<script setup lang="ts">
definePageMeta({ middleware: 'auth' })

interface Atencion {
  id: string
  fecha: string
  tipo: string
  motivo: string | null
  diagnostico: string | null
  tratamiento: string | null
  indicaciones: string | null
  proximo_control: string | null
  negocio: { id: string; nombre: string } | null
  profesional: { nombre: string | null } | null
  recetas: { id: string; medicamento: string; dosis: string | null; frecuencia: string | null; duracion_dias: number | null; indicaciones: string | null }[]
  mediciones?: { tipo: string; valor: number; unidad: string | null }[]
  nota_tutor?: string | null
  pagado?: Record<string, number> | null
}
interface Preventivo {
  id: string
  tipo: string
  producto: string
  aplicada_en: string
  proxima_en: string | null
  notas: string | null
  cargada_por_tutor: boolean
  negocio: { nombre: string } | null
}
interface Turno {
  id: string
  inicio: string
  estado: string
  motivo: string | null
  negocio: { id: string; nombre: string; direccion: string | null } | null
  servicio: { nombre: string } | null
}
interface Ficha {
  mascota: Mascota & { foto: string | null; peso_min: number | null; peso_max: number | null }
  reposiciones: { id: string; receta_id: string; estado: string; respuesta: string | null; creado_en: string }[]
  adjuntos: Adjunto[]
  mi_rol: string
  atenciones: Atencion[]
  preventivos: Preventivo[]
  mediciones: { valor: number; medido_en: string }[]
  condiciones: { id: string; tipo: string; descripcion: string }[]
  turnos: Turno[]
}
type Pestania = 'libreta' | 'cuidados' | 'historia' | 'peso' | 'turnos' | 'gastos' | 'archivos' | 'compartir' | 'chapita' | 'carnet' | 'memorial' | 'datos'

const route = useRoute()
const api = useApi()
const id = String(route.params.id)
const base = `/mis-mascotas/${id}`

const f = ref<Ficha | null>(null)
const error = ref('')
const errorAccion = ref('')
const guardando = ref(false)
const inicial = String(route.query.ver ?? '')
const pestania = ref<Pestania>(['libreta', 'cuidados', 'historia', 'peso', 'turnos', 'gastos', 'archivos', 'compartir', 'chapita', 'carnet', 'memorial', 'datos'].includes(inicial) ? (inicial as Pestania) : 'libreta')
const hoy = fechaLocal(new Date())
const prev = reactive({ tipo: 'vacuna', producto: '', aplicada_en: hoy, proxima_en: '' })
const mostrarPrev = ref(false)
const peso = reactive({ kg: '', fecha: hoy })

useHead(() => ({ title: f.value ? `${f.value.mascota.nombre} · Vete` : 'Mi mascota · Vete' }))

const ahora = Date.now()
const proximos = computed(() => (f.value?.turnos ?? []).filter((t) => ['pedido', 'confirmado'].includes(t.estado) && new Date(t.inicio).getTime() > ahora).reverse())
const pasados = computed(() => (f.value?.turnos ?? []).filter((t) => !proximos.value.includes(t)))
const pendientes = computed(() =>
  (f.value?.preventivos ?? [])
    .filter((p) => p.proxima_en)
    .reduce<Record<string, Preventivo>>((acc, p) => {
      const clave = `${p.tipo}|${p.producto.toLowerCase()}`
      if (!acc[clave] || acc[clave].aplicada_en < p.aplicada_en) acc[clave] = p
      return acc
    }, {}),
)
const proximasDosis = computed(() => Object.values(pendientes.value).sort((a, b) => (a.proxima_en! < b.proxima_en! ? -1 : 1)))

function falla(e: unknown, defecto: string) {
  errorAccion.value = e instanceof Error ? e.message : defecto
}

async function cargar() {
  if (!esUuid(id)) {
    error.value = 'No encontramos esa mascota'
    return
  }
  try {
    f.value = await api.get<Ficha>(base)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
  }
}

async function guardarPrev() {
  errorAccion.value = ''
  try {
    await api.post(`${base}/preventivos`, {
      tipo: prev.tipo,
      producto: prev.producto,
      aplicada_en: prev.aplicada_en,
      proxima_en: prev.proxima_en || null,
    })
    Object.assign(prev, { producto: '', proxima_en: '' })
    mostrarPrev.value = false
    await cargar()
  } catch (e) {
    falla(e, 'No se pudo guardar')
  }
}

async function borrarPrev(p: Preventivo) {
  errorAccion.value = ''
  try {
    await api.pedir(`${base}/preventivos/${p.id}`, { method: 'DELETE' })
    await cargar()
  } catch (e) {
    falla(e, 'No se pudo borrar')
  }
}

async function guardarPeso() {
  errorAccion.value = ''
  try {
    await api.post(`${base}/peso`, { peso_kg: Number(peso.kg.replace(',', '.')), medido_en: peso.fecha })
    peso.kg = ''
    await cargar()
  } catch (e) {
    falla(e, 'No se pudo guardar')
  }
}

async function cancelar(t: Turno) {
  errorAccion.value = ''
  try {
    await api.post(`/mis-turnos/${t.id}/cancelar`)
    await cargar()
  } catch (e) {
    falla(e, 'No se pudo cancelar')
  }
}

async function guardarDatos(cuerpo: Record<string, unknown>) {
  guardando.value = true
  errorAccion.value = ''
  try {
    await api.put(base, cuerpo)
    await cargar()
    pestania.value = 'libreta'
  } catch (e) {
    falla(e, 'No se pudo guardar')
  } finally {
    guardando.value = false
  }
}

const misResenas = ref<Record<string, { id: string; turno_id: string; puntaje: number; comentario: string | null; respuesta: string | null }>>({})

async function cargarResenas() {
  const lista = await api.get<{ id: string; turno_id: string; puntaje: number; comentario: string | null; respuesta: string | null }[]>('/mis-resenas').catch(() => [])
  misResenas.value = Object.fromEntries(lista.map((r) => [r.turno_id, r]))
}

const puedeOpinar = (inicio: string) => Date.now() - new Date(inicio).getTime() < 60 * 24 * 3600 * 1000

watch(pestania, (p) => {
  if (p === 'turnos') cargarResenas()
}, { immediate: true })

const TEXTO_PEDIDO: Record<string, string> = {
  pendiente: 'Reposición pedida',
  aprobado: 'Reposición aprobada',
  rechazado: 'Reposición rechazada',
  cancelado: 'Pedido cancelado',
}

function pedidoDe(recetaId: string) {
  return f.value?.reposiciones.find((p) => p.receta_id === recetaId) ?? null
}

async function pedirReposicion(recetaId: string) {
  errorAccion.value = ''
  try {
    await api.post(`${base}/recetas/${recetaId}/reposicion`, {})
    await cargar()
  } catch (e) {
    falla(e, 'No se pudo pedir')
  }
}

async function cancelarPedido(pedidoId: string) {
  errorAccion.value = ''
  try {
    await api.pedir(`${base}/reposiciones/${pedidoId}`, { method: 'DELETE' })
    await cargar()
  } catch (e) {
    falla(e, 'No se pudo cancelar')
  }
}

const prefill = ref<PlanCuidado | null>(null)

function planDeReceta(a: Atencion, r: Atencion['recetas'][number]) {
  const inicio = fechaLocal(new Date())
  let hasta: string | null = null
  if (r.duracion_dias) {
    const fin = new Date()
    fin.setDate(fin.getDate() + r.duracion_dias - 1)
    hasta = fechaLocal(fin)
  }
  prefill.value = {
    tipo: 'medicacion',
    nombre: r.medicamento,
    detalle: [r.dosis, r.frecuencia].filter(Boolean).join(' · ') || null,
    desde: inicio,
    hasta,
    receta_id: r.id,
  }
  pestania.value = 'cuidados'
}

onMounted(cargar)
</script>

<template>
  <main class="pagina">
    <NuxtLink to="/inicio" class="volver">← Mis mascotas</NuxtLink>
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-else-if="!f" class="mensaje">Cargando…</p>
    <template v-else>
      <header class="cabecera">
        <FotoMascota :foto="f.mascota.foto" :especie="f.mascota.especie" :mascota-id="id" :editable="f.mi_rol === 'titular'" @cambiada="cargar" />
        <h1>{{ f.mascota.nombre }}</h1>
        <p class="mensaje">
          {{ ESPECIES[f.mascota.especie] }}{{ f.mascota.raza ? ` · ${f.mascota.raza}` : '' }}{{
            f.mascota.fecha_nacimiento ? ` · ${edad(f.mascota.fecha_nacimiento)}` : ''
          }}{{ f.mascota.castrada ? ' · castrado/a' : '' }}{{ f.mascota.microchip ? ` · chip ${f.mascota.microchip}` : '' }}
        </p>
        <div class="accesos">
          <NuxtLink class="boton secundario" :to="{ path: '/asistente', query: { mascota: id } }"><Icono nombre="message-circle" /> Preguntar al asistente</NuxtLink>
          <NuxtLink class="boton secundario" :to="{ path: '/perdidas/publicar', query: { tipo: 'perdida', mascota: id } }"><Icono nombre="search" /> Se perdió</NuxtLink>
        </div>
      </header>

      <section v-if="f.condiciones.length" class="alertas">
        <span v-for="c in f.condiciones" :key="c.id" class="alerta" :data-tipo="c.tipo">
          {{ c.tipo === 'alergia' ? 'Alergia' : c.tipo === 'cronica' ? 'Crónica' : 'Atención' }}: {{ c.descripcion }}
        </span>
      </section>

      <nav class="pestanias">
        <button :class="{ activa: pestania === 'libreta' }" type="button" @click="pestania = 'libreta'">Libreta</button>
        <button :class="{ activa: pestania === 'cuidados' }" type="button" @click="pestania = 'cuidados'">Cuidados</button>
        <button :class="{ activa: pestania === 'historia' }" type="button" @click="pestania = 'historia'">Historia</button>
        <button :class="{ activa: pestania === 'peso' }" type="button" @click="pestania = 'peso'">Peso</button>
        <button :class="{ activa: pestania === 'turnos' }" type="button" @click="pestania = 'turnos'">
          Turnos{{ proximos.length ? ` (${proximos.length})` : '' }}
        </button>
        <button :class="{ activa: pestania === 'gastos' }" type="button" @click="pestania = 'gastos'">Gastos</button>
        <button :class="{ activa: pestania === 'archivos' }" type="button" @click="pestania = 'archivos'">Archivos</button>
        <button :class="{ activa: pestania === 'compartir' }" type="button" @click="pestania = 'compartir'">Compartir</button>
        <button :class="{ activa: pestania === 'carnet' }" type="button" @click="pestania = 'carnet'">Carnet</button>
        <button :class="{ activa: pestania === 'chapita' }" type="button" @click="pestania = 'chapita'">Chapita QR</button>
        <button :class="{ activa: pestania === 'memorial' }" type="button" @click="pestania = 'memorial'">Memorial</button>
        <button v-if="f.mi_rol === 'titular'" :class="{ activa: pestania === 'datos' }" type="button" @click="pestania = 'datos'">
          Datos
        </button>
      </nav>
      <p v-if="errorAccion" class="mensaje error">{{ errorAccion }}</p>

      <section v-if="pestania === 'libreta'" class="formulario">
        <div v-if="proximasDosis.length" class="tarjeta proximas">
          <strong>Próximas dosis</strong>
          <p v-for="p in proximasDosis" :key="p.id" :class="{ vencida: p.proxima_en! < hoy }">
            {{ fechaCorta(p.proxima_en!) }} · {{ TIPOS_PREVENTIVO[p.tipo] }}: {{ p.producto }}
            <small v-if="p.proxima_en! < hoy">(atrasada)</small>
          </p>
        </div>
        <form v-if="mostrarPrev" class="tarjeta formulario" @submit.prevent="guardarPrev">
          <p class="mensaje">Cargá las vacunas o desparasitaciones de la libreta de papel.</p>
          <div class="fila">
            <label class="campo">
              Tipo
              <select v-model="prev.tipo">
                <option v-for="(t, k) in TIPOS_PREVENTIVO" :key="k" :value="k">{{ t }}</option>
              </select>
            </label>
            <label class="campo">
              Producto
              <input v-model="prev.producto" required minlength="2" maxlength="120" placeholder="Ej.: Antirrábica" />
            </label>
          </div>
          <div class="fila">
            <label class="campo">
              Aplicada el
              <input v-model="prev.aplicada_en" type="date" :max="hoy" required />
            </label>
            <label class="campo">
              Próxima dosis
              <input v-model="prev.proxima_en" type="date" :min="prev.aplicada_en" />
            </label>
          </div>
          <div class="acciones">
            <button class="boton">Guardar</button>
            <button class="enlace" type="button" @click="mostrarPrev = false">Cancelar</button>
          </div>
          <small class="nota">Si cargás la próxima dosis, te avisamos por email una semana antes.</small>
        </form>
        <button v-else class="boton secundario" type="button" @click="mostrarPrev = true">Cargar vacuna o desparasitación</button>
        <p v-if="!f.preventivos.length" class="mensaje">Todavía no hay registros.</p>
        <table v-else class="tabla">
          <thead>
            <tr><th>Aplicada</th><th>Qué</th><th>Dónde</th><th></th></tr>
          </thead>
          <tbody>
            <tr v-for="p in f.preventivos" :key="p.id">
              <td>{{ fechaCorta(p.aplicada_en) }}</td>
              <td>{{ TIPOS_PREVENTIVO[p.tipo] }}: {{ p.producto }}</td>
              <td>{{ p.cargada_por_tutor ? 'Cargada por vos' : p.negocio?.nombre ?? '—' }}</td>
              <td>
                <button v-if="p.cargada_por_tutor" class="enlace" type="button" :aria-label="`Borrar ${p.producto}`" @click="borrarPrev(p)">
                  borrar
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </section>

      <CuidadosMascota v-else-if="pestania === 'cuidados'" :mascota-id="id" :prefill="prefill" @usado="prefill = null" />

      <section v-else-if="pestania === 'historia'" class="formulario">
        <p v-if="!f.atenciones.length" class="mensaje">
          Cuando una veterinaria de Vete atienda a {{ f.mascota.nombre }}, vas a ver acá el diagnóstico, el tratamiento y las recetas.
        </p>
        <article v-for="a in f.atenciones" :key="a.id" class="tarjeta atencion">
          <header>
            <strong>{{ fechaCorta(a.fecha) }} · {{ a.tipo }}</strong>
            <small>{{ a.negocio?.nombre }}{{ a.profesional?.nombre ? ` · ${a.profesional.nombre}` : '' }}</small>
          </header>
          <p v-if="a.motivo"><b>Motivo:</b> {{ a.motivo }}</p>
          <p v-if="a.mediciones?.length" class="medidas">
            <span v-for="m in a.mediciones" :key="m.tipo">
              {{ m.tipo === 'peso' ? 'Peso' : 'Temperatura' }}: {{ String(m.valor).replace('.', ',') }} {{ m.unidad }}
            </span>
          </p>
          <p v-if="a.diagnostico"><b>Diagnóstico:</b> {{ a.diagnostico }}</p>
          <p v-if="a.tratamiento"><b>Tratamiento:</b> {{ a.tratamiento }}</p>
          <p v-if="a.indicaciones"><b>Indicaciones:</b> {{ a.indicaciones }}</p>
          <ul v-if="a.recetas?.length" class="receta">
            <li v-for="(r, i) in a.recetas" :key="i" class="item-receta">
              ℞ {{ r.medicamento }}{{ r.dosis ? ` · ${r.dosis}` : '' }}{{ r.frecuencia ? ` · ${r.frecuencia}` : '' }}{{
                r.duracion_dias ? ` · ${r.duracion_dias} días` : ''
              }}{{ r.indicaciones ? ` · ${r.indicaciones}` : '' }}
              <button class="enlace" type="button" @click="planDeReceta(a, r)">Agregar a cuidados</button>
              <template v-if="pedidoDe(r.id)">
                <span class="pedido" :data-estado="pedidoDe(r.id)!.estado">
                  {{ TEXTO_PEDIDO[pedidoDe(r.id)!.estado] }}{{ pedidoDe(r.id)!.respuesta ? `: ${pedidoDe(r.id)!.respuesta}` : '' }}
                </span>
                <button v-if="pedidoDe(r.id)!.estado === 'pendiente'" class="enlace" type="button" @click="cancelarPedido(pedidoDe(r.id)!.id)">cancelar pedido</button>
                <button v-else class="enlace" type="button" @click="pedirReposicion(r.id)">pedir otra vez</button>
              </template>
              <button v-else class="enlace" type="button" @click="pedirReposicion(r.id)">Pedir reposición</button>
            </li>
          </ul>
          <p v-if="a.proximo_control" class="mensaje"><b>Próximo control:</b> {{ fechaCorta(a.proximo_control) }}</p>
          <p v-for="x in f.adjuntos.filter((x) => x.atencion_id === a.id)" :key="x.id" class="adjunto">
            <Icono nombre="paperclip" /> <a v-if="x.url" :href="x.url" target="_blank" rel="noopener noreferrer">{{ x.nombre }}</a><span v-else>{{ x.nombre }}</span>
          </p>
          <VisitaTutor
            :key="`${a.id}-${a.nota_tutor ?? ''}-${JSON.stringify(a.pagado ?? {})}`"
            :mascota-id="id"
            :atencion-id="a.id"
            :nota="a.nota_tutor ?? null"
            :pagado="a.pagado ?? null"
            @cambio="cargar"
          />
        </article>
      </section>

      <section v-else-if="pestania === 'peso'" class="formulario">
        <form class="tarjeta fila peso" @submit.prevent="guardarPeso">
          <label class="campo">
            Peso (kg)
            <input v-model="peso.kg" required inputmode="decimal" pattern="\d{1,3}([.,]\d{1,3})?" placeholder="12,5" />
          </label>
          <label class="campo">
            Fecha
            <input v-model="peso.fecha" type="date" :max="hoy" required />
          </label>
          <button class="boton">Anotar</button>
        </form>
        <RangoPeso
          :key="`${f.mascota.peso_min}-${f.mascota.peso_max}`"
          :ruta="`${base}/rango-peso`"
          :min="f.mascota.peso_min"
          :max="f.mascota.peso_max"
          :editable="f.mi_rol === 'titular'"
          @guardado="cargar"
        />
        <p v-if="!f.mediciones.length" class="mensaje">Todavía no hay pesos registrados.</p>
        <template v-else>
          <div class="tarjeta"><GraficoPeso :puntos="f.mediciones" :min="f.mascota.peso_min" :max="f.mascota.peso_max" /></div>
          <table class="tabla">
            <thead>
              <tr><th>Fecha</th><th>Peso</th></tr>
            </thead>
            <tbody>
              <tr v-for="p in [...f.mediciones].reverse()" :key="p.medido_en">
                <td>{{ fechaCorta(p.medido_en) }}</td>
                <td>{{ String(p.valor).replace('.', ',') }} kg</td>
              </tr>
            </tbody>
          </table>
        </template>
      </section>

      <section v-else-if="pestania === 'turnos'" class="formulario">
        <NuxtLink class="boton secundario" to="/explorar">Pedir un turno</NuxtLink>
        <p v-if="!f.turnos.length" class="mensaje">No hay turnos en los últimos meses.</p>
        <article v-for="t in proximos" :key="t.id" class="tarjeta turno proximo">
          <strong>{{ fechaHora(t.inicio) }}</strong>
          <span>{{ t.servicio?.nombre ?? 'Turno' }} · {{ t.negocio?.nombre }}</span>
          <small v-if="t.negocio?.direccion">{{ t.negocio.direccion }}</small>
          <button class="enlace" type="button" @click="cancelar(t)">Cancelar turno</button>
        </article>
        <article v-for="t in pasados" :key="t.id" class="tarjeta turno">
          <strong>{{ fechaHora(t.inicio) }}</strong>
          <span>{{ t.servicio?.nombre ?? 'Turno' }} · {{ t.negocio?.nombre }}</span>
          <small>{{ ESTADOS_TURNO[t.estado] ?? t.estado }}</small>
          <ResenaTurno
            v-if="t.estado === 'atendido' && (misResenas[t.id] || puedeOpinar(t.inicio))"
            :key="misResenas[t.id]?.id ?? t.id"
            :turno-id="t.id"
            :resena="misResenas[t.id]"
            @guardada="cargarResenas"
          />
        </article>
      </section>

      <ArchivosMascota
        v-else-if="pestania === 'archivos'"
        :adjuntos="f.adjuntos"
        :mascota-id="id"
        :atenciones="f.atenciones"
        puede-subir
        @cambio="cargar"
      />

      <GastosMascota
        v-else-if="pestania === 'gastos'"
        :mascota-id="id"
        :nombre-mascota="f.mascota.nombre"
        :soy-titular="f.mi_rol === 'titular'"
      />

      <PersonasMascota
        v-else-if="pestania === 'compartir'"
        :mascota-id="id"
        :nombre-mascota="f.mascota.nombre"
        :soy-titular="f.mi_rol === 'titular'"
        @transferida="cargar"
      />

      <MemorialMascota v-else-if="pestania === 'memorial'" :mascota-id="id" :nombre-mascota="f.mascota.nombre" :soy-titular="f.mi_rol === 'titular'" @cambio="cargar" />

      <CarnetMascota v-else-if="pestania === 'carnet'" :mascota-id="id" :nombre-mascota="f.mascota.nombre" :mi-rol="f.mi_rol" />

      <PlacaMascota
        v-else-if="pestania === 'chapita'"
        :mascota-id="id"
        :nombre-mascota="f.mascota.nombre"
        :soy-titular="f.mi_rol === 'titular'"
      />

      <section v-else class="formulario">
        <MascotaForm :inicial="f.mascota" :guardando="guardando" error="" @guardar="guardarDatos" @cancelar="pestania = 'libreta'" />
      </section>
    </template>
  </main>
</template>

<style scoped>
.accesos {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  justify-content: center;
}
.pedido {
  margin-left: 0.5rem;
  font-size: 0.8rem;
  padding: 0.1rem 0.45rem;
  border-radius: 999px;
  background: var(--chip-pendiente-bg);
  color: var(--chip-pendiente-texto);
}
.pedido[data-estado='aprobado'] {
  background: var(--chip-ok-bg);
  color: var(--chip-ok-texto);
}
.pedido[data-estado='rechazado'] {
  background: var(--chip-mal-bg);
  color: var(--chip-mal-texto);
}
.item-receta .enlace {
  margin-left: 0.5rem;
  font-size: 0.85rem;
}
.adjunto a {
  color: var(--accion);
}
.medidas {
  display: flex;
  gap: 1rem;
  color: var(--texto-suave);
}
.volver {
  color: var(--accion);
  font-size: 0.9rem;
}
.cabecera h1 {
  margin: 0.5rem 0 0.25rem;
}
.cabecera p {
  margin: 0.15rem 0;
}
.alertas {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
  margin: 0.75rem 0;
}
.alerta {
  font-size: 0.85rem;
  font-weight: 600;
  padding: 0.2rem 0.6rem;
  border-radius: 999px;
  background: var(--chip-mal-bg);
  color: var(--chip-mal-texto);
}
.alerta[data-tipo='cronica'],
.alerta[data-tipo='otra'] {
  background: var(--chip-pendiente-bg);
  color: var(--chip-pendiente-texto);
}
.pestanias {
  display: flex;
  gap: 0.25rem;
  margin: 0.5rem 0 1rem;
  border-bottom: 1px solid var(--borde);
  overflow-x: auto;
}
.pestanias button {
  font: inherit;
  background: none;
  border: none;
  padding: 0.5rem 0.75rem;
  color: var(--texto-suave);
  cursor: pointer;
  border-bottom: 2px solid transparent;
  white-space: nowrap;
}
.pestanias button.activa {
  color: var(--accion);
  border-bottom-color: var(--accion);
  font-weight: 600;
}
.proximas {
  display: grid;
  gap: 0.25rem;
  border-left: 4px solid var(--destacado);
}
.proximas p {
  margin: 0;
  font-size: 0.95rem;
}
.atencion {
  display: grid;
  gap: 0.3rem;
  border-left: 4px solid var(--acento);
}
.atencion header {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  text-transform: capitalize;
}
.atencion header small {
  color: var(--texto-suave);
  text-transform: none;
}
.atencion p {
  margin: 0;
  font-size: 0.95rem;
}
.receta {
  margin: 0.25rem 0 0;
  padding: 0.5rem 0.75rem;
  list-style: none;
  background: var(--bg);
  border-radius: var(--radio-control);
  font-size: 0.9rem;
}
.tabla {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.9rem;
  background: var(--superficie);
  border-radius: var(--radio);
  overflow: hidden;
}
.tabla th,
.tabla td {
  text-align: left;
  padding: 0.5rem;
  border-bottom: 1px solid var(--borde);
}
.tabla th {
  color: var(--texto-suave);
  font-weight: 600;
}
.vencida {
  color: var(--peligro);
  font-weight: 600;
}
.peso {
  align-items: end;
}
.turno {
  display: grid;
  gap: 0.15rem;
  justify-items: start;
}
.turno span,
.turno small {
  color: var(--texto-suave);
  font-size: 0.9rem;
}
.turno.proximo {
  border-left: 4px solid var(--destacado);
}
.acciones {
  display: flex;
  gap: 1rem;
  align-items: center;
}
.nota {
  color: var(--texto-suave);
}
</style>
