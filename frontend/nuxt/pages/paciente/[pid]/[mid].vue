<script setup lang="ts">
definePageMeta({ middleware: 'auth' })

interface Receta {
  id: string
  medicamento: string
  dosis: string | null
  frecuencia: string | null
  duracion_dias: number | null
}
interface Atencion {
  id: string
  fecha: string
  tipo: string
  motivo: string | null
  anamnesis: string | null
  examen: string | null
  diagnostico: string | null
  tratamiento: string | null
  indicaciones: string | null
  proximo_control: string | null
  recetas: Receta[]
  mediciones?: { tipo: string; valor: number; unidad: string | null }[]
  profesional: { nombre: string | null; email: string | null } | null
}
interface Preventivo {
  id: string
  tipo: string
  producto: string
  lote: string | null
  aplicada_en: string
  proxima_en: string | null
}
interface Condicion {
  id: string
  tipo: string
  descripcion: string
  activa: boolean
}
interface Historia extends Paciente {
  atenciones: Atencion[]
  preventivos: Preventivo[]
  mediciones: { tipo: string; valor: number; medido_en: string }[]
  condiciones: Condicion[]
  foto: string | null
  adjuntos: Adjunto[]
  peso_min: number | null
  peso_max: number | null
}

const route = useRoute()
const api = useApi()
const pid = String(route.params.pid)
const mid = String(route.params.mid)
const turnoId = typeof route.query.turno === 'string' && esUuid(route.query.turno) ? route.query.turno : null
const motivoTurno = typeof route.query.motivo === 'string' ? route.query.motivo : null
const base = `/prestadores/${pid}/pacientes/${mid}`

const h = ref<Historia | null>(null)
const error = ref('')
const pestania = ref<'historia' | 'preventivos' | 'cuidados' | 'peso' | 'archivos'>('historia')
const nuevaAtencion = ref(!!turnoId)
const guardando = ref(false)
const errorForm = ref('')

const TIPOS_PREV: Record<string, string> = {
  vacuna: 'Vacuna',
  desparasitacion_interna: 'Desparasitación interna',
  desparasitacion_externa: 'Desparasitación externa',
  otro: 'Otro',
}
const prev = reactive({ tipo: 'vacuna', producto: '', lote: '', aplicada_en: fechaLocal(new Date()), proxima_en: '' })
const cond = reactive({ tipo: 'alergia', descripcion: '' })
const mostrarCond = ref(false)

const fecha = (iso: string) => new Date(iso.length === 10 ? `${iso}T12:00:00` : iso).toLocaleDateString('es-AR')
const pesos = computed(() => (h.value?.mediciones ?? []).filter((m) => m.tipo === 'peso'))
const alertas = computed(() => (h.value?.condiciones ?? []).filter((c) => c.activa))
const hoy = fechaLocal(new Date())

useHead(() => ({ title: h.value ? `${h.value.mascota.nombre} · Historia clínica` : 'Historia clínica' }))

async function cargar() {
  if (!esUuid(pid) || !esUuid(mid)) {
    error.value = 'No encontramos ese paciente'
    return
  }
  try {
    h.value = await api.get<Historia>(`${base}/historia`)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar la historia'
  }
}

async function guardarAtencion(cuerpo: Record<string, unknown>) {
  guardando.value = true
  errorForm.value = ''
  try {
    await api.post(`${base}/atenciones`, cuerpo)
    nuevaAtencion.value = false
    if (turnoId) navigateTo({ path: route.path }, { replace: true })
    await cargar()
  } catch (e) {
    errorForm.value = e instanceof Error ? e.message : 'No se pudo guardar'
  } finally {
    guardando.value = false
  }
}

async function guardarPreventivo() {
  errorForm.value = ''
  try {
    await api.post(`${base}/preventivos`, {
      tipo: prev.tipo,
      producto: prev.producto,
      lote: prev.lote || null,
      aplicada_en: prev.aplicada_en,
      proxima_en: prev.proxima_en || null,
    })
    Object.assign(prev, { producto: '', lote: '', proxima_en: '' })
    await cargar()
  } catch (e) {
    errorForm.value = e instanceof Error ? e.message : 'No se pudo guardar'
  }
}

async function guardarCondicion() {
  errorForm.value = ''
  try {
    await api.post(`${base}/condiciones`, { tipo: cond.tipo, descripcion: cond.descripcion, activa: true })
    cond.descripcion = ''
    mostrarCond.value = false
    await cargar()
  } catch (e) {
    errorForm.value = e instanceof Error ? e.message : 'No se pudo guardar'
  }
}

async function desactivar(c: Condicion) {
  await api.put(`${base}/condiciones/${c.id}`, { tipo: c.tipo, descripcion: c.descripcion, activa: false }).catch(() => {})
  await cargar()
}

onMounted(cargar)
</script>

<template>
  <main class="pagina">
    <NuxtLink :to="`/negocio/${pid}`" class="volver">← Volver al panel</NuxtLink>
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-else-if="!h" class="mensaje">Cargando…</p>
    <template v-else>
      <header class="cabecera">
        <FotoMascota :foto="h.foto" :especie="h.mascota.especie" :mascota-id="mid" :prestador-id="pid" editable @cambiada="cargar" />
        <h1>{{ h.mascota.nombre }}</h1>
        <p class="mensaje">
          {{ ESPECIES[h.mascota.especie] }}{{ h.mascota.raza ? ` · ${h.mascota.raza}` : '' }}{{
            h.mascota.sexo !== 'desconocido' ? ` · ${h.mascota.sexo}` : ''
          }}{{ h.mascota.fecha_nacimiento ? ` · ${edad(h.mascota.fecha_nacimiento)}` : '' }}{{
            h.mascota.castrada ? ' · castrado/a' : ''
          }}{{ h.mascota.microchip ? ` · chip ${h.mascota.microchip}` : '' }}
        </p>
        <p class="mensaje">
          Tutor: {{ h.tutor.nombre ?? '—' }}{{ h.tutor.telefono ? ` · ${h.tutor.telefono}` : '' }}{{
            h.tutor.email ? ` · ${h.tutor.email}` : ''
          }}
        </p>
      </header>

      <section class="alertas">
        <span v-for="c in alertas" :key="c.id" class="alerta" :data-tipo="c.tipo">
          {{ c.tipo === 'alergia' ? 'Alergia' : c.tipo === 'cronica' ? 'Crónica' : 'Atención' }}: {{ c.descripcion }}
          <button class="x" type="button" :aria-label="`Quitar ${c.descripcion}`" @click="desactivar(c)">×</button>
        </span>
        <button v-if="!mostrarCond" class="enlace" type="button" @click="mostrarCond = true">+ alergia o condición</button>
        <form v-else class="cond" @submit.prevent="guardarCondicion">
          <select v-model="cond.tipo" aria-label="Tipo">
            <option value="alergia">Alergia</option>
            <option value="cronica">Crónica</option>
            <option value="otra">Otra</option>
          </select>
          <input v-model="cond.descripcion" required minlength="2" maxlength="300" placeholder="Ej.: penicilina" aria-label="Descripción" />
          <button class="boton" type="submit">Agregar</button>
          <button class="enlace" type="button" @click="mostrarCond = false">cancelar</button>
        </form>
      </section>

      <nav class="pestanias">
        <button :class="{ activa: pestania === 'historia' }" type="button" @click="pestania = 'historia'">Historia</button>
        <button :class="{ activa: pestania === 'preventivos' }" type="button" @click="pestania = 'preventivos'">
          Vacunas y desparasitación
        </button>
        <button :class="{ activa: pestania === 'cuidados' }" type="button" @click="pestania = 'cuidados'">Cuidados</button>
        <button :class="{ activa: pestania === 'peso' }" type="button" @click="pestania = 'peso'">Peso</button>
        <button :class="{ activa: pestania === 'archivos' }" type="button" @click="pestania = 'archivos'">
          Archivos{{ h.adjuntos.length ? ` (${h.adjuntos.length})` : '' }}
        </button>
      </nav>
      <p v-if="errorForm && !nuevaAtencion" class="mensaje error">{{ errorForm }}</p>

      <section v-if="pestania === 'historia'" class="formulario">
        <AtencionForm
          v-if="nuevaAtencion"
          :guardando="guardando"
          :error="errorForm"
          :turno-id="turnoId"
          :motivo-inicial="motivoTurno"
          @guardar="guardarAtencion"
          @cancelar="nuevaAtencion = false"
        />
        <button v-else class="boton" type="button" @click="nuevaAtencion = true">Nueva atención</button>
        <p v-if="!h.atenciones.length" class="mensaje">Todavía no hay atenciones cargadas en este negocio.</p>
        <article v-for="a in h.atenciones" :key="a.id" class="tarjeta atencion">
          <header>
            <strong>{{ fecha(a.fecha) }} · {{ a.tipo }}</strong>
            <small v-if="a.profesional">{{ a.profesional.nombre || a.profesional.email }}</small>
          </header>
          <p v-if="a.motivo"><b>Motivo:</b> {{ a.motivo }}</p>
          <p v-if="a.mediciones?.length" class="medidas">
            <span v-for="m in a.mediciones" :key="m.tipo">
              {{ m.tipo === 'peso' ? 'Peso' : 'Temperatura' }}: {{ String(m.valor).replace('.', ',') }} {{ m.unidad }}
            </span>
          </p>
          <p v-if="a.anamnesis"><b>Anamnesis:</b> {{ a.anamnesis }}</p>
          <p v-if="a.examen"><b>Examen:</b> {{ a.examen }}</p>
          <p v-if="a.diagnostico"><b>Diagnóstico:</b> {{ a.diagnostico }}</p>
          <p v-if="a.tratamiento"><b>Tratamiento:</b> {{ a.tratamiento }}</p>
          <p v-if="a.indicaciones"><b>Indicaciones:</b> {{ a.indicaciones }}</p>
          <ul v-if="a.recetas?.length" class="receta">
            <li v-for="r in a.recetas" :key="r.id">
              ℞ {{ r.medicamento }}{{ r.dosis ? ` · ${r.dosis}` : '' }}{{ r.frecuencia ? ` · ${r.frecuencia}` : '' }}{{
                r.duracion_dias ? ` · ${r.duracion_dias} días` : ''
              }}
            </li>
          </ul>
          <p v-if="a.proximo_control" class="mensaje"><b>Próximo control:</b> {{ fecha(a.proximo_control) }}</p>
          <p v-for="x in h.adjuntos.filter((x) => x.atencion_id === a.id)" :key="x.id" class="adjunto">
            <Icono nombre="paperclip" /> <a v-if="x.url" :href="x.url" target="_blank" rel="noopener noreferrer">{{ x.nombre }}</a><span v-else>{{ x.nombre }}</span>
          </p>
        </article>
      </section>

      <section v-else-if="pestania === 'preventivos'" class="formulario">
        <form class="tarjeta formulario" @submit.prevent="guardarPreventivo">
          <div class="fila">
            <label class="campo">
              Tipo
              <select v-model="prev.tipo">
                <option v-for="(t, k) in TIPOS_PREV" :key="k" :value="k">{{ t }}</option>
              </select>
            </label>
            <label class="campo">
              Producto
              <input v-model="prev.producto" required minlength="2" maxlength="120" placeholder="Ej.: Séxtuple" />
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
          <label class="campo">
            Lote (opcional)
            <input v-model="prev.lote" maxlength="60" />
          </label>
          <button class="boton">Registrar</button>
          <small class="nota">Si cargás la próxima dosis, al tutor le llega un aviso una semana antes.</small>
        </form>
        <p v-if="!h.preventivos.length" class="mensaje">Sin registros.</p>
        <table v-else class="tabla">
          <thead>
            <tr><th>Aplicada</th><th>Tipo</th><th>Producto</th><th>Próxima</th></tr>
          </thead>
          <tbody>
            <tr v-for="p in h.preventivos" :key="p.id">
              <td>{{ fecha(p.aplicada_en) }}</td>
              <td>{{ TIPOS_PREV[p.tipo] }}</td>
              <td>{{ p.producto }}{{ p.lote ? ` (lote ${p.lote})` : '' }}</td>
              <td :class="{ vencida: p.proxima_en && p.proxima_en < hoy }">{{ p.proxima_en ? fecha(p.proxima_en) : '—' }}</td>
            </tr>
          </tbody>
        </table>
      </section>

      <CuidadosMascota v-else-if="pestania === 'cuidados'" :mascota-id="mid" :prestador-id="pid" />

      <ArchivosMascota
        v-else-if="pestania === 'archivos'"
        :adjuntos="h.adjuntos"
        :mascota-id="mid"
        :prestador-id="pid"
        :atenciones="h.atenciones"
        puede-subir
        @cambio="cargar"
      />

      <section v-else class="formulario">
        <RangoPeso
          :key="`${h.peso_min}-${h.peso_max}`"
          :ruta="`${base}/rango-peso`"
          :min="h.peso_min"
          :max="h.peso_max"
          editable
          @guardado="cargar"
        />
        <p v-if="!pesos.length" class="mensaje">Todavía no hay pesos registrados. Se cargan en cada atención.</p>
        <template v-else>
          <div class="tarjeta"><GraficoPeso :puntos="pesos" :min="h.peso_min" :max="h.peso_max" /></div>
          <table class="tabla">
            <thead>
              <tr><th>Fecha</th><th>Peso</th></tr>
            </thead>
            <tbody>
              <tr v-for="(p, i) in [...pesos].reverse()" :key="i">
                <td>{{ fecha(p.medido_en) }}</td>
                <td>{{ String(p.valor).replace('.', ',') }} kg</td>
              </tr>
            </tbody>
          </table>
        </template>
      </section>
    </template>
  </main>
</template>

<style scoped>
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
  color: var(--texto-suave);
}
.alertas {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
  align-items: center;
  margin: 0.75rem 0;
}
.alerta {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  font-size: 0.85rem;
  font-weight: 600;
  padding: 0.2rem 0.3rem 0.2rem 0.6rem;
  border-radius: 999px;
  background: var(--chip-mal-bg);
  color: var(--chip-mal-texto);
}
.alerta[data-tipo='cronica'],
.alerta[data-tipo='otra'] {
  background: var(--chip-pendiente-bg);
  color: var(--chip-pendiente-texto);
}
.x {
  border: none;
  background: none;
  color: inherit;
  cursor: pointer;
  font-size: 1rem;
  line-height: 1;
}
.cond {
  display: flex;
  gap: 0.3rem;
  flex-wrap: wrap;
}
.cond select,
.cond input {
  font: inherit;
  padding: 0.35rem;
  border: 1px solid var(--borde);
  border-radius: 6px;
  background: var(--superficie);
  color: var(--texto);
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
.nota {
  color: var(--texto-suave);
  font-size: 0.8rem;
}
</style>
