<script setup lang="ts">
definePageMeta({ middleware: 'auth' })

interface Negocio extends DatosNegocio {
  id: string
  horario: Record<string, string[][]>
  turnos_online: boolean
  anticipacion_horas: number
  dias_maximos: number
  estado: 'pendiente' | 'aprobado' | 'rechazado' | 'suspendido'
  mi_rol: string | null
  es_prueba?: boolean
  pedidos_online: boolean
  retiro_en_local: boolean
  envio_a_domicilio: boolean
  envio_costo: number
  envio_gratis_desde: number | null
  envio_zona: string | null
  pedido_minimo: number
  puntos_activo: boolean
  puntos_por_mil: number
  valor_punto: number
  puntos_minimo_canje: number
  especies_aceptadas: string[]
  tamanos_aceptados: string[]
  a_domicilio: boolean
  zona_km: number | null
  modulos?: string[]
  modulos_opcionales?: string[]
  modulos_activos?: string[]
}

interface Servicio {
  id: string
  nombre: string
  descripcion: string | null
  categoria: string | null
  duracion_min: number
  precio: number | null
  activo: boolean
  modalidad: 'turno' | 'estadia'
  unidad_precio: 'servicio' | 'hora' | 'noche' | 'dia'
  capacidad: number | null
}

const route = useRoute()
const api = useApi()
const negocio = ref<Negocio | null>(null)
const servicios = ref<Servicio[]>([])
const error = ref('')
const pestania = ref<'hoy' | 'agenda' | 'pacientes' | 'recetas' | 'servicios' | 'productos' | 'pedidos' | 'promos' | 'caja' | 'estadias' | 'adopciones' | 'campanas' | 'contenidos' | 'resenas' | 'equipo' | 'datos'>(
  useRoute().query.ver === 'recetas' ? 'recetas' : useRoute().query.ver === 'pedidos' ? 'pedidos' : useRoute().query.ver === 'estadias' ? 'estadias' : useRoute().query.ver === 'adopciones' ? 'adopciones' : useRoute().query.ver === 'campanas' ? 'campanas' : 'hoy',
)
const pedidosPendientes = ref(0)
const pedidosNuevos = ref(0)
const estadiasPedidas = ref(0)
const solicitudesAdopcion = ref(0)
const aportesPorConfirmar = ref(0)
const esCuidador = computed(() => ['paseador', 'guarderia'].includes(negocio.value?.tipo ?? ''))
/** ¿El negocio tiene este módulo? (si el backend todavía no manda módulos, se muestra todo como antes) */
function tiene(m: Modulo) {
  const activos = negocio.value?.modulos_activos
  return !activos || activos.includes(m)
}
const usaEstadias = computed(() => tiene('estadias'))
type Pestania = typeof pestania.value
const MODULO_DE: Record<Pestania, Modulo> = {
  hoy: 'datos',
  agenda: 'agenda',
  pacientes: 'pacientes',
  recetas: 'recetas',
  servicios: 'servicios',
  estadias: 'estadias',
  adopciones: 'adopciones',
  campanas: 'campanas',
  productos: 'productos',
  pedidos: 'productos',
  promos: 'productos',
  caja: 'caja',
  contenidos: 'contenidos',
  resenas: 'resenas',
  equipo: 'equipo',
  datos: 'datos',
}
const ORDEN: Pestania[] = ['hoy', 'agenda', 'estadias', 'adopciones', 'productos', 'pedidos', 'pacientes', 'recetas', 'campanas', 'servicios', 'promos', 'caja', 'contenidos', 'resenas', 'equipo', 'datos']
function visible(p: Pestania) {
  if (!tiene(MODULO_DE[p])) return false
  if (p === 'caja') return esTitular.value || negocio.value?.mi_rol === 'recepcion'
  return true
}
/** Pestaña inicial: la pedida en ?ver= si corresponde, si no la principal del tipo. */
function elegirInicial() {
  const pedida = route.query.ver as Pestania | undefined
  if (pedida && pedida in MODULO_DE && visible(pedida)) pestania.value = pedida
  else if (!visible(pestania.value)) pestania.value = ORDEN.find(visible) ?? 'datos'
}
function irA(p: string) {
  if (p in MODULO_DE && visible(p as Pestania)) pestania.value = p as Pestania
}
function modulosGuardados(n: unknown) {
  negocio.value = n as Negocio
  if (!visible(pestania.value)) pestania.value = 'datos'
}
const mascotaParaTurno = ref<string | null>(null)

function darTurno(mascotaId: string) {
  mascotaParaTurno.value = null
  pestania.value = 'agenda'
  nextTick(() => (mascotaParaTurno.value = mascotaId))
}
const guardandoDatos = ref(false)
const avisoDatos = ref('')

const esTitular = computed(() => negocio.value?.mi_rol === 'titular' || useSesion().yo.value?.usuario.rol === 'admin')

useHead(() => ({ title: negocio.value ? `${negocio.value.nombre} · Mi negocio` : 'Mi negocio · Vete' }))

const textoEstado: Record<string, string> = {
  pendiente: 'En revisión: todavía no aparece en Explorar. Mientras tanto podés cargar tus servicios.',
  aprobado: 'Publicado: ya aparece en Explorar.',
  rechazado: 'El alta fue rechazada. Revisá los datos o escribinos.',
  suspendido: 'Suspendido: no aparece en Explorar.',
}

async function cargar() {
  const id = route.params.id
  if (!esUuid(id)) {
    error.value = 'No encontramos ese negocio'
    return
  }
  try {
    const [n, s] = await Promise.all([
      api.get<Negocio>(`/prestadores/${id}`),
      api.get<Servicio[]>(`/prestadores/${id}/servicios`),
    ])
    negocio.value = n
    servicios.value = s
    elegirInicial()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
  }
}

async function guardarDatos(datos: DatosNegocio) {
  if (!negocio.value) return
  guardandoDatos.value = true
  avisoDatos.value = ''
  try {
    negocio.value = await api.put<Negocio>(`/prestadores/${negocio.value.id}`, datos)
    avisoDatos.value = 'Datos guardados'
  } catch (e) {
    avisoDatos.value = e instanceof Error ? e.message : 'No se pudieron guardar'
  } finally {
    guardandoDatos.value = false
  }
}

const vacio = (): Omit<Servicio, 'id'> => ({
  nombre: '',
  descripcion: null,
  categoria: null,
  duracion_min: 30,
  precio: null,
  activo: true,
  modalidad: 'turno',
  unidad_precio: 'servicio',
  capacidad: null,
})
const editando = ref<string | null>(null)
const borrador = reactive(vacio())
const guardandoServicio = ref(false)
const errorServicio = ref('')

function abrir(s?: Servicio) {
  errorServicio.value = ''
  editando.value = s ? s.id : 'nuevo'
  Object.assign(borrador, s ? { ...s } : vacio())
}

function cerrar() {
  editando.value = null
}

async function guardarServicio() {
  if (!negocio.value) return
  guardandoServicio.value = true
  errorServicio.value = ''
  const cuerpo = {
    nombre: borrador.nombre,
    descripcion: borrador.descripcion?.trim() || null,
    categoria: borrador.categoria?.trim() || null,
    duracion_min: Number(borrador.duracion_min),
    precio: borrador.precio === null || (borrador.precio as unknown) === '' ? null : Number(borrador.precio),
    activo: borrador.activo,
    modalidad: borrador.modalidad,
    unidad_precio: borrador.unidad_precio,
    capacidad: borrador.modalidad === 'estadia' ? Number(borrador.capacidad) || null : null,
  }
  const base = `/prestadores/${negocio.value.id}/servicios`
  try {
    if (editando.value === 'nuevo') {
      servicios.value.push(await api.post<Servicio>(base, cuerpo))
    } else {
      const s = await api.put<Servicio>(`${base}/${editando.value}`, cuerpo)
      servicios.value = servicios.value.map((x) => (x.id === s.id ? s : x))
    }
    cerrar()
  } catch (e) {
    errorServicio.value = e instanceof Error ? e.message : 'No se pudo guardar'
  } finally {
    guardandoServicio.value = false
  }
}

async function borrarServicio() {
  if (!negocio.value || !editando.value || editando.value === 'nuevo') return
  guardandoServicio.value = true
  try {
    await api.pedir(`/prestadores/${negocio.value.id}/servicios/${editando.value}`, { method: 'DELETE' })
    servicios.value = servicios.value.filter((x) => x.id !== editando.value)
    cerrar()
  } catch (e) {
    errorServicio.value = e instanceof Error ? e.message : 'No se pudo borrar'
  } finally {
    guardandoServicio.value = false
  }
}

async function contarPedidos() {
  if (!negocio.value) return
  if (tiene('recetas')) {
    const lista = await api.get<unknown[]>(`/prestadores/${negocio.value.id}/reposiciones?estado=pendiente`).catch(() => [])
    pedidosPendientes.value = lista.length
  }
  if (tiene('productos')) {
    const pedidos = await api.get<Pedido[]>(`/prestadores/${negocio.value.id}/pedidos?vista=activos`).catch(() => [])
    pedidosNuevos.value = pedidos.filter((p) => p.estado === 'nuevo').length
  }
  if (usaEstadias.value) {
    const est = await api.get<{ estado: string }[]>(`/prestadores/${negocio.value.id}/estadias?vista=activas`).catch(() => [])
    estadiasPedidas.value = est.filter((e) => e.estado === 'pedida').length
  }
}

onMounted(async () => {
  await cargar()
  contarPedidos()
})
</script>

<template>
  <main class="pagina">
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-else-if="!negocio" class="mensaje">Cargando…</p>
    <template v-else>
      <h1>{{ negocio.nombre }}</h1>
      <div class="tarjeta estado">
        <span class="etiqueta" :data-estado="negocio.estado">{{ negocio.estado }}</span>
        <span>{{ textoEstado[negocio.estado] }}</span>
        <span v-if="negocio.es_prueba" class="etiqueta" data-estado="pendiente">Comercio de prueba (ficticio)</span>
        <NuxtLink v-if="negocio.estado === 'aprobado'" :to="`/p/${negocio.id}`">Ver ficha pública</NuxtLink>
      </div>

      <nav class="pestanias">
        <button :class="{ activa: pestania === 'hoy' }" type="button" @click="pestania = 'hoy'">Hoy</button>
        <button v-if="visible('agenda')" :class="{ activa: pestania === 'agenda' }" type="button" @click="pestania = 'agenda'">Agenda</button>
        <button v-if="visible('pacientes')" :class="{ activa: pestania === 'pacientes' }" type="button" @click="pestania = 'pacientes'">Pacientes</button>
        <button v-if="visible('recetas')" :class="{ activa: pestania === 'recetas' }" type="button" @click="pestania = 'recetas'">
          Recetas<span v-if="pedidosPendientes" class="contador">{{ pedidosPendientes }}</span>
        </button>
        <button v-if="visible('servicios')" :class="{ activa: pestania === 'servicios' }" type="button" @click="pestania = 'servicios'">Servicios</button>
        <button v-if="visible('estadias')" :class="{ activa: pestania === 'estadias' }" type="button" @click="pestania = 'estadias'">
          Estadías<span v-if="estadiasPedidas" class="contador">{{ estadiasPedidas }}</span>
        </button>
        <button v-if="visible('adopciones')" :class="{ activa: pestania === 'adopciones' }" type="button" @click="pestania = 'adopciones'">
          Adopciones<span v-if="solicitudesAdopcion" class="contador">{{ solicitudesAdopcion }}</span>
        </button>
        <button v-if="visible('campanas')" :class="{ activa: pestania === 'campanas' }" type="button" @click="pestania = 'campanas'">
          Campañas<span v-if="aportesPorConfirmar" class="contador">{{ aportesPorConfirmar }}</span>
        </button>
        <button v-if="visible('productos')" :class="{ activa: pestania === 'productos' }" type="button" @click="pestania = 'productos'">Productos</button>
        <button v-if="visible('pedidos')" :class="{ activa: pestania === 'pedidos' }" type="button" @click="pestania = 'pedidos'">
          Pedidos<span v-if="pedidosNuevos" class="contador">{{ pedidosNuevos }}</span>
        </button>
        <button v-if="visible('promos')" :class="{ activa: pestania === 'promos' }" type="button" @click="pestania = 'promos'">Cupones y puntos</button>
        <button v-if="visible('caja')" :class="{ activa: pestania === 'caja' }" type="button" @click="pestania = 'caja'">Caja</button>
        <button v-if="visible('contenidos')" :class="{ activa: pestania === 'contenidos' }" type="button" @click="pestania = 'contenidos'">Contenidos</button>
        <button v-if="visible('resenas')" :class="{ activa: pestania === 'resenas' }" type="button" @click="pestania = 'resenas'">Reseñas</button>
        <button v-if="visible('equipo')" :class="{ activa: pestania === 'equipo' }" type="button" @click="pestania = 'equipo'">Equipo</button>
        <button :class="{ activa: pestania === 'datos' }" type="button" @click="pestania = 'datos'">Datos</button>
      </nav>

      <NegocioHoy v-if="pestania === 'hoy'" :prestador-id="negocio.id" :nombre="negocio.nombre" @ir="irA" />
      <AgendaNegocio
        v-else-if="pestania === 'agenda'"
        :prestador-id="negocio.id"
        :mascota-inicial="mascotaParaTurno"
        :con-mensajes="esCuidador"
        @ir-a-pacientes="pestania = 'pacientes'"
      />

      <PacientesNegocio v-else-if="pestania === 'pacientes'" :prestador-id="negocio.id" @dar-turno="darTurno" />

      <section v-else-if="pestania === 'servicios'" class="formulario">
        <p v-if="!servicios.length && editando === null" class="mensaje">
          Todavía no cargaste servicios. Son los que la gente ve en tu ficha, con su precio.
        </p>
        <template v-for="s in servicios" :key="s.id">
          <button v-if="editando !== s.id" class="tarjeta servicio" type="button" :disabled="!esTitular" @click="abrir(s)">
            <span>
              <strong>{{ s.nombre }}</strong>
              <small>
                {{ s.modalidad === 'estadia' ? `Estadía · ${s.capacidad} lugar${s.capacidad === 1 ? '' : 'es'}` : `${s.duracion_min} min` }}{{ s.activo ? '' : ' · pausado' }}
              </small>
            </span>
            <span>{{ formatoPrecio(s.precio) }}{{ s.precio !== null ? POR_UNIDAD[s.unidad_precio] : '' }}</span>
          </button>
          <ServicioEditor
            v-else
            :borrador="borrador"
            :guardando="guardandoServicio"
            :error="errorServicio"
            puede-borrar
            @guardar="guardarServicio"
            @cancelar="cerrar"
            @borrar="borrarServicio"
          />
        </template>
        <ServicioEditor
          v-if="editando === 'nuevo'"
          :borrador="borrador"
          :guardando="guardandoServicio"
          :error="errorServicio"
          @guardar="guardarServicio"
          @cancelar="cerrar"
        />
        <button v-if="esTitular && editando === null" class="boton" type="button" @click="abrir()">Agregar servicio</button>
      </section>

      <RecetasNegocio
        v-else-if="pestania === 'recetas'"
        :prestador-id="negocio.id"
        :puede-responder="esTitular || negocio.mi_rol === 'profesional'"
        @pendientes="(n) => (pedidosPendientes = n)"
      />

      <ProductosNegocio
        v-else-if="pestania === 'productos'"
        :prestador-id="negocio.id"
        :puede-editar="esTitular || negocio.mi_rol === 'recepcion'"
        :puede-borrar="esTitular"
      />

      <PedidosNegocio
        v-else-if="pestania === 'pedidos'"
        :prestador-id="negocio.id"
        :es-titular="esTitular"
        :puede-gestionar="esTitular || negocio.mi_rol === 'recepcion'"
        :inicial="negocio"
        @nuevos="(n) => (pedidosNuevos = n)"
        @config="(c) => negocio && Object.assign(negocio, c)"
      />

      <PromosNegocio
        v-else-if="pestania === 'promos'"
        :prestador-id="negocio.id"
        :es-titular="esTitular"
        :inicial="negocio"
        :pedidos-online="negocio.pedidos_online"
        @config="(c) => negocio && Object.assign(negocio, c)"
      />

      <EstadiasNegocio
        v-else-if="pestania === 'estadias'"
        :prestador-id="negocio.id"
        :puede-gestionar="esTitular || negocio.mi_rol === 'recepcion'"
        @pendientes="(n) => (estadiasPedidas = n)"
      />

      <AdopcionesNegocio
        v-else-if="pestania === 'adopciones'"
        :prestador-id="negocio.id"
        :puede-gestionar="esTitular || negocio.mi_rol === 'recepcion'"
        :puede-borrar="esTitular"
        @pendientes="(n) => (solicitudesAdopcion = n)"
      />

      <CampanasNegocio
        v-else-if="pestania === 'campanas'"
        :prestador-id="negocio.id"
        :puede-gestionar="esTitular || negocio.mi_rol === 'recepcion'"
        :puede-borrar="esTitular"
        @pendientes="(n) => (aportesPorConfirmar = n)"
      />

      <CajaNegocio v-else-if="pestania === 'caja'" :prestador-id="negocio.id" :es-titular="esTitular" />

      <ContenidosEditor
        v-else-if="pestania === 'contenidos'"
        :base="`/prestadores/${negocio.id}/contenidos`"
        :puede-escribir="esTitular || negocio.mi_rol === 'profesional'"
        :puede-borrar="esTitular"
      />

      <ResenasNegocio v-else-if="pestania === 'resenas'" :prestador-id="negocio.id" :soy-titular="esTitular" />

      <EquipoNegocio
        v-else-if="pestania === 'equipo'"
        :prestador-id="negocio.id"
        :nombre-negocio="negocio.nombre"
        :es-titular="esTitular"
      />

      <section v-else>
        <HorarioNegocio
          v-if="esTitular"
          :prestador-id="negocio.id"
          :inicial="negocio"
          :con-turnos="tiene('agenda')"
          @guardado="(n) => (negocio = n)"
        />
        <template v-if="esTitular && (esCuidador || usaEstadias)">
          <h3 class="subtitulo">Perfil de cuidador</h3>
          <PerfilCuidador :prestador-id="negocio.id" :inicial="negocio" @guardado="(p) => negocio && Object.assign(negocio, p)" />
        </template>
        <template v-if="esTitular && negocio.modulos_opcionales?.length">
          <h3 class="subtitulo">Módulos</h3>
          <ModulosNegocio
            :prestador-id="negocio.id"
            :opcionales="negocio.modulos_opcionales"
            :elegidos="negocio.modulos ?? []"
            @guardado="modulosGuardados"
          />
        </template>
        <h3 v-if="esTitular" class="subtitulo">Datos del negocio</h3>
        <FormNegocio
          v-if="esTitular"
          :inicial="negocio"
          texto-boton="Guardar cambios"
          :cargando="guardandoDatos"
          @guardar="guardarDatos"
        >
          <template #mensajes>
            <p v-if="avisoDatos" class="mensaje">{{ avisoDatos }}</p>
          </template>
        </FormNegocio>
        <p v-else class="mensaje">Solo el titular puede cambiar los datos del negocio.</p>
      </section>
    </template>
  </main>
</template>

<style scoped>
.contador {
  margin-left: 0.3rem;
  padding: 0 0.4rem;
  border-radius: 999px;
  background: var(--dorado);
  color: var(--verde-profundo, #274e13);
  font-size: 0.75rem;
  font-weight: 700;
}
.subtitulo {
  font-size: 1rem;
  color: var(--accion);
  margin: 1.5rem 0 0.5rem;
}
.estado {
  display: grid;
  gap: 0.4rem;
  justify-items: start;
  font-size: 0.9rem;
}
.estado a {
  color: var(--accion);
  font-weight: 600;
}
.pestanias {
  display: flex;
  overflow-x: auto;
  gap: 0.25rem;
  margin: 1.25rem 0 1rem;
  border-bottom: 1px solid var(--borde);
}
.pestanias button {
  font: inherit;
  background: none;
  border: none;
  padding: 0.5rem 0.75rem;
  color: var(--texto-suave);
  cursor: pointer;
  border-bottom: 2px solid transparent;
}
.pestanias button.activa {
  color: var(--accion);
  border-bottom-color: var(--accion);
  font-weight: 600;
}
.servicio {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  font: inherit;
  color: inherit;
  text-align: left;
  cursor: pointer;
  width: 100%;
}
.servicio:disabled {
  cursor: default;
}
.servicio small {
  display: block;
  color: var(--texto-suave);
}
</style>
