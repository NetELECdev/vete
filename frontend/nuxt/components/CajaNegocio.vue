<script setup lang="ts">
interface Resumen {
  ventas: number
  anuladas: number
  total: number
  por_medio: { medio: string; nombre: string; total: number }[]
  ingresos: number
  egresos: number
  efectivo_esperado: number
  movimientos: { id: string; tipo: string; monto: number; detalle: string; creado_en: string }[]
}
interface EstadoCaja {
  abierta: null | {
    id: string
    abierta_en: string
    monto_inicial: number
    quien: { nombre: string | null; email: string | null } | null
    resumen: Resumen
  }
  ultima?: { cerrada_en: string; monto_contado: number; efectivo_esperado: number } | null
  ventas?: Venta[]
}
interface Catalogo {
  tipo: 'producto' | 'servicio'
  id: string
  nombre: string
  precio: number
  stock: number | null
}
interface Linea {
  clave: number
  producto_id: string | null
  servicio_id: string | null
  descripcion: string
  cantidad: number
  precio: string
  stock: number | null
}

const props = defineProps<{ prestadorId: string; esTitular: boolean }>()
const api = useApi()
const vista = ref<'caja' | 'historial'>('caja')
const estado = ref<EstadoCaja | null>(null)
const error = ref('')
const montoInicial = ref('')
const ocupado = ref(false)

const catalogo = ref<Catalogo[]>([])
const busqueda = ref('')
const lineas = ref<Linea[]>([])
let claves = 0
const descuento = ref('')
const medio = ref('efectivo')
const cliente = ref('')
const errorVenta = ref('')
const ultimaVenta = ref<Venta | null>(null)

const mov = reactive({ tipo: 'egreso', monto: '', detalle: '' })
const verMov = ref(false)
const cierre = reactive({ contado: '', notas: '' })
const verCierre = ref(false)
const resultadoCierre = ref<(Resumen & { monto_contado: number; diferencia: number }) | null>(null)
const anulando = ref<string | null>(null)
const motivoAnulacion = ref('')

const sugerencias = computed(() => {
  const q = busqueda.value.trim().toLowerCase()
  if (!q) return []
  return catalogo.value.filter((c) => c.nombre.toLowerCase().includes(q)).slice(0, 8)
})
const subtotal = computed(() =>
  lineas.value.reduce((s, l) => s + (leerNumero(l.precio) || 0) * (Number(l.cantidad) || 0), 0),
)
const total = computed(() => Math.max(0, subtotal.value - (leerNumero(descuento.value) || 0)))

async function cargar() {
  error.value = ''
  try {
    estado.value = await api.get<EstadoCaja>(`/prestadores/${props.prestadorId}/caja`)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar la caja'
  }
}

async function cargarCatalogo() {
  const [prods, servs] = await Promise.all([
    api.get<{ id: string; nombre: string; precio: number; precio_oferta: number | null; oferta_hasta: string | null; stock: number | null; activo: boolean }[]>(
      `/prestadores/${props.prestadorId}/productos`,
    ).catch(() => []),
    api.get<{ id: string; nombre: string; precio: number | null; activo: boolean }[]>(`/prestadores/${props.prestadorId}/servicios`).catch(() => []),
  ])
  const hoy = fechaLocal(new Date())
  catalogo.value = [
    ...prods.filter((p) => p.activo).map((p) => ({
      tipo: 'producto' as const,
      id: p.id,
      nombre: p.nombre,
      precio: p.precio_oferta !== null && (!p.oferta_hasta || p.oferta_hasta >= hoy) ? p.precio_oferta : p.precio,
      stock: p.stock,
    })),
    ...servs.filter((s) => s.activo).map((s) => ({ tipo: 'servicio' as const, id: s.id, nombre: s.nombre, precio: s.precio ?? 0, stock: null })),
  ]
}

async function abrir() {
  const monto = leerNumero(montoInicial.value) ?? 0
  if (Number.isNaN(monto)) {
    error.value = 'Revisá el monto inicial'
    return
  }
  ocupado.value = true
  try {
    estado.value = await api.post<EstadoCaja>(`/prestadores/${props.prestadorId}/caja/abrir`, { monto_inicial: monto })
    resultadoCierre.value = null
    montoInicial.value = ''
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo abrir'
  } finally {
    ocupado.value = false
  }
}

function agregar(c: Catalogo) {
  const existente = lineas.value.find((l) => (c.tipo === 'producto' ? l.producto_id : l.servicio_id) === c.id)
  if (existente) existente.cantidad++
  else
    lineas.value.push({
      clave: ++claves,
      producto_id: c.tipo === 'producto' ? c.id : null,
      servicio_id: c.tipo === 'servicio' ? c.id : null,
      descripcion: c.nombre,
      cantidad: 1,
      precio: String(c.precio).replace('.', ','),
      stock: c.stock,
    })
  busqueda.value = ''
}

function agregarLibre() {
  lineas.value.push({ clave: ++claves, producto_id: null, servicio_id: null, descripcion: busqueda.value.trim(), cantidad: 1, precio: '', stock: null })
  busqueda.value = ''
}

function limpiarVenta() {
  lineas.value = []
  descuento.value = ''
  cliente.value = ''
  medio.value = 'efectivo'
  errorVenta.value = ''
}

async function cobrar() {
  errorVenta.value = ''
  const items = lineas.value.map((l) => ({
    producto_id: l.producto_id,
    servicio_id: l.servicio_id,
    descripcion: l.descripcion.trim() || null,
    cantidad: Number(l.cantidad),
    precio_unitario: leerNumero(l.precio),
  }))
  if (items.some((i) => i.precio_unitario === null || Number.isNaN(i.precio_unitario) || !i.cantidad)) {
    errorVenta.value = 'Revisá cantidades y precios'
    return
  }
  if (items.some((i) => !i.producto_id && !i.servicio_id && !i.descripcion)) {
    errorVenta.value = 'Falta la descripción de un concepto'
    return
  }
  const desc = leerNumero(descuento.value) ?? 0
  if (Number.isNaN(desc)) {
    errorVenta.value = 'Revisá el descuento'
    return
  }
  ocupado.value = true
  try {
    ultimaVenta.value = await api.post<Venta>(`/prestadores/${props.prestadorId}/ventas`, {
      items,
      descuento: desc,
      medio_pago: medio.value,
      cliente_nombre: cliente.value.trim() || null,
    })
    limpiarVenta()
    await Promise.all([cargar(), cargarCatalogo()])
  } catch (e) {
    errorVenta.value = e instanceof Error ? e.message : 'No se pudo registrar la venta'
  } finally {
    ocupado.value = false
  }
}

async function guardarMovimiento() {
  const monto = leerNumero(mov.monto)
  if (!monto || Number.isNaN(monto) || mov.detalle.trim().length < 2) {
    error.value = 'Completá el monto y el detalle'
    return
  }
  ocupado.value = true
  try {
    await api.post(`/prestadores/${props.prestadorId}/caja/movimientos`, { tipo: mov.tipo, monto, detalle: mov.detalle })
    Object.assign(mov, { monto: '', detalle: '' })
    verMov.value = false
    await cargar()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo guardar'
  } finally {
    ocupado.value = false
  }
}

async function cerrar() {
  const contado = leerNumero(cierre.contado)
  if (contado === null || Number.isNaN(contado)) {
    error.value = 'Contá el efectivo e ingresá el monto'
    return
  }
  ocupado.value = true
  try {
    resultadoCierre.value = await api.post(`/prestadores/${props.prestadorId}/caja/cerrar`, { monto_contado: contado, notas: cierre.notas || null })
    Object.assign(cierre, { contado: '', notas: '' })
    verCierre.value = false
    ultimaVenta.value = null
    await cargar()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cerrar'
  } finally {
    ocupado.value = false
  }
}

async function anular(v: Venta) {
  if (motivoAnulacion.value.trim().length < 3) {
    error.value = 'Escribí el motivo de la anulación'
    return
  }
  ocupado.value = true
  try {
    await api.post(`/prestadores/${props.prestadorId}/ventas/${v.id}/anular`, { motivo: motivoAnulacion.value })
    anulando.value = null
    motivoAnulacion.value = ''
    await Promise.all([cargar(), cargarCatalogo()])
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo anular'
  } finally {
    ocupado.value = false
  }
}

onMounted(() => {
  cargar()
  cargarCatalogo()
})
</script>

<template>
  <section class="formulario">
    <div class="vistas">
      <button :class="{ activa: vista === 'caja' }" type="button" @click="vista = 'caja'">Caja</button>
      <button :class="{ activa: vista === 'historial' }" type="button" @click="vista = 'historial'">Ventas y cierres</button>
    </div>

    <HistorialVentas v-if="vista === 'historial'" :prestador-id="prestadorId" />

    <template v-else>
      <p v-if="error" class="mensaje error">{{ error }}</p>
      <p v-if="!estado" class="mensaje">Cargando…</p>

      <div v-if="resultadoCierre" class="tarjeta cierre-ok">
        <strong>Caja cerrada</strong>
        <span>{{ resultadoCierre.ventas }} ventas por {{ formatoPrecio(resultadoCierre.total) }}.</span>
        <span>
          Efectivo esperado {{ formatoPrecio(resultadoCierre.efectivo_esperado) }}, contado {{ formatoPrecio(resultadoCierre.monto_contado) }}:
          <strong :class="{ mal: resultadoCierre.diferencia !== 0 }">
            {{ resultadoCierre.diferencia === 0 ? 'sin diferencia' : `diferencia de ${formatoPrecio(resultadoCierre.diferencia)}` }}
          </strong>
        </span>
      </div>

      <form v-if="estado && !estado.abierta" class="tarjeta formulario" @submit.prevent="abrir">
        <strong>La caja está cerrada</strong>
        <small v-if="estado.ultima" class="nota">Último cierre: {{ fechaHora(estado.ultima.cerrada_en) }}.</small>
        <label class="campo">
          Efectivo inicial en la caja ($)
          <input v-model="montoInicial" inputmode="decimal" placeholder="0" />
        </label>
        <button class="boton" :disabled="ocupado">Abrir caja</button>
      </form>

      <template v-else-if="estado?.abierta">
        <p class="nota">
          Caja abierta {{ fechaHora(estado.abierta.abierta_en) }} por {{ estado.abierta.quien?.nombre || estado.abierta.quien?.email }},
          con {{ formatoPrecio(estado.abierta.monto_inicial) }} de inicio.
        </p>

        <div v-if="ultimaVenta" class="tarjeta venta-ok">
          <span>Venta Nº {{ numeroComprobante(ultimaVenta.numero) }} por {{ formatoPrecio(ultimaVenta.total) }} registrada.</span>
          <NuxtLink :to="`/comprobante/${prestadorId}/${ultimaVenta.id}`" target="_blank">Ver e imprimir comprobante</NuxtLink>
        </div>

        <div class="tarjeta formulario">
          <h3>Nueva venta</h3>
          <div class="buscador">
            <input v-model="busqueda" placeholder="Buscar producto o servicio, o escribir un concepto" aria-label="Buscar" />
            <ul v-if="busqueda.trim()" class="sugerencias">
              <li v-for="c in sugerencias" :key="c.tipo + c.id">
                <button type="button" @click="agregar(c)">
                  {{ c.nombre }}
                  <small>{{ formatoPrecio(c.precio) }}{{ c.tipo === 'servicio' ? ' · servicio' : c.stock !== null ? ` · stock ${c.stock}` : '' }}</small>
                </button>
              </li>
              <li>
                <button type="button" @click="agregarLibre">+ Agregar "{{ busqueda.trim() }}" como concepto libre</button>
              </li>
            </ul>
          </div>
          <table v-if="lineas.length" class="lineas">
            <thead>
              <tr><th>Concepto</th><th>Cant.</th><th>Precio</th><th>Subtotal</th><th></th></tr>
            </thead>
            <tbody>
              <tr v-for="l in lineas" :key="l.clave">
                <td>
                  <input v-if="!l.producto_id && !l.servicio_id" v-model="l.descripcion" maxlength="160" aria-label="Concepto" />
                  <span v-else>{{ l.descripcion }}</span>
                  <small v-if="l.stock !== null && l.cantidad > l.stock" class="mal">Stock: {{ l.stock }}</small>
                </td>
                <td><input v-model.number="l.cantidad" type="number" min="1" max="999" class="corto" aria-label="Cantidad" /></td>
                <td><input v-model="l.precio" inputmode="decimal" class="medio" aria-label="Precio" /></td>
                <td>{{ formatoPrecio((leerNumero(l.precio) || 0) * (Number(l.cantidad) || 0)) }}</td>
                <td><button class="enlace" type="button" aria-label="Quitar" @click="lineas = lineas.filter((x) => x.clave !== l.clave)">✕</button></td>
              </tr>
            </tbody>
          </table>
          <template v-if="lineas.length">
            <div class="fila">
              <label class="campo">
                Descuento ($)
                <input v-model="descuento" inputmode="decimal" placeholder="0" />
              </label>
              <label class="campo">
                Medio de pago
                <select v-model="medio">
                  <option v-for="(t, k) in MEDIOS_PAGO" :key="k" :value="k">{{ t }}</option>
                </select>
              </label>
              <label class="campo">
                Cliente (opcional)
                <input v-model="cliente" maxlength="120" />
              </label>
            </div>
            <p class="total">Total {{ formatoPrecio(total) }}</p>
            <p v-if="errorVenta" class="mensaje error">{{ errorVenta }}</p>
            <div class="acciones">
              <button class="boton" type="button" :disabled="ocupado" @click="cobrar">{{ ocupado ? 'Registrando…' : 'Cobrar' }}</button>
              <button class="enlace" type="button" @click="limpiarVenta">Descartar</button>
            </div>
          </template>
        </div>

        <div class="tarjeta formulario">
          <h3>Resumen de esta caja</h3>
          <dl class="resumen">
            <div v-for="m in estado.abierta.resumen.por_medio" :key="m.medio"><dt>{{ m.nombre }}</dt><dd>{{ formatoPrecio(m.total) }}</dd></div>
            <div v-if="estado.abierta.resumen.ingresos"><dt>Ingresos de efectivo</dt><dd>{{ formatoPrecio(estado.abierta.resumen.ingresos) }}</dd></div>
            <div v-if="estado.abierta.resumen.egresos"><dt>Retiros y pagos</dt><dd>− {{ formatoPrecio(estado.abierta.resumen.egresos) }}</dd></div>
            <div class="fuerte"><dt>Total vendido ({{ estado.abierta.resumen.ventas }})</dt><dd>{{ formatoPrecio(estado.abierta.resumen.total) }}</dd></div>
            <div class="fuerte"><dt>Efectivo que debería haber</dt><dd>{{ formatoPrecio(estado.abierta.resumen.efectivo_esperado) }}</dd></div>
          </dl>
          <ul v-if="estado.abierta.resumen.movimientos.length" class="movs">
            <li v-for="m in estado.abierta.resumen.movimientos" :key="m.id">
              {{ m.tipo === 'egreso' ? '↑ Salió' : '↓ Entró' }} {{ formatoPrecio(m.monto) }}: {{ m.detalle }}
            </li>
          </ul>
          <div class="acciones">
            <button class="enlace" type="button" @click="verMov = !verMov">Registrar retiro o ingreso de efectivo</button>
            <button class="enlace" type="button" @click="verCierre = !verCierre">Cerrar caja</button>
          </div>
          <form v-if="verMov" class="formulario" @submit.prevent="guardarMovimiento">
            <div class="fila">
              <label class="campo">
                Tipo
                <select v-model="mov.tipo">
                  <option value="egreso">Retiro o pago (sale efectivo)</option>
                  <option value="ingreso">Ingreso (entra efectivo)</option>
                </select>
              </label>
              <label class="campo">
                Monto ($)
                <input v-model="mov.monto" inputmode="decimal" required />
              </label>
            </div>
            <label class="campo">
              Detalle
              <input v-model="mov.detalle" maxlength="200" required placeholder="Ej.: pago a proveedor de alimento" />
            </label>
            <button class="boton secundario" :disabled="ocupado">Guardar</button>
          </form>
          <form v-if="verCierre" class="formulario" @submit.prevent="cerrar">
            <label class="campo">
              Efectivo contado en la caja ($)
              <input v-model="cierre.contado" inputmode="decimal" required />
            </label>
            <label class="campo">
              Notas (opcional)
              <input v-model="cierre.notas" maxlength="500" />
            </label>
            <button class="boton" :disabled="ocupado">Cerrar caja</button>
          </form>
        </div>

        <h3>Ventas de esta caja</h3>
        <p v-if="!estado.ventas?.length" class="mensaje">Todavía no hay ventas.</p>
        <article v-for="v in estado.ventas" :key="v.id" class="tarjeta venta" :class="{ anulada: v.estado === 'anulada' }">
          <header>
            <span>
              <strong>Nº {{ numeroComprobante(v.numero) }}</strong>
              <small>
                {{ fechaHora(v.creado_en) }} · {{ MEDIOS_PAGO[v.medio_pago] }}{{ v.origen === 'pedido' ? ' · pedido online' : '' }}{{ v.cliente_nombre ? ` · ${v.cliente_nombre}` : '' }}
              </small>
            </span>
            <span>{{ formatoPrecio(v.total) }}</span>
          </header>
          <small class="nota">{{ v.items.map((i) => `${i.cantidad} × ${i.descripcion}`).join(', ') }}</small>
          <small v-if="v.estado === 'anulada'" class="mal">Anulada: {{ v.motivo_anulacion }}</small>
          <div class="acciones">
            <NuxtLink :to="`/comprobante/${prestadorId}/${v.id}`" target="_blank">Comprobante</NuxtLink>
            <template v-if="esTitular && v.estado === 'emitida'">
              <button v-if="anulando !== v.id" class="enlace mal" type="button" @click="anulando = v.id">Anular</button>
              <span v-else class="anular">
                <input v-model="motivoAnulacion" maxlength="300" placeholder="Motivo" aria-label="Motivo" />
                <button class="enlace mal" type="button" :disabled="ocupado" @click="anular(v)">Sí, anular</button>
              </span>
            </template>
          </div>
        </article>
      </template>
    </template>
  </section>
</template>

<style scoped>
h3 {
  font-size: 1rem;
  color: var(--accion);
  margin: 0;
}
.vistas {
  display: inline-flex;
  border: 1px solid var(--borde);
  border-radius: 999px;
  overflow: hidden;
  align-self: start;
}
.vistas button {
  font: inherit;
  border: none;
  background: var(--superficie);
  color: var(--texto-suave);
  padding: 0.3rem 0.9rem;
  cursor: pointer;
}
.vistas button.activa {
  background: var(--accion);
  color: var(--bg);
  font-weight: 600;
}
.nota {
  color: var(--texto-suave);
}
.mal {
  color: var(--peligro);
}
.cierre-ok,
.venta-ok {
  display: grid;
  gap: 0.25rem;
  background: var(--chip-ok-bg);
  color: var(--chip-ok-texto);
}
.venta-ok a {
  color: var(--accion);
  font-weight: 600;
}
.buscador {
  position: relative;
}
.buscador input,
.lineas input,
.anular input {
  font: inherit;
  width: 100%;
  padding: 0.45rem 0.6rem;
  border: 1px solid var(--borde);
  border-radius: var(--radio-control);
  background: var(--superficie);
  color: var(--texto);
  box-sizing: border-box;
}
.sugerencias {
  list-style: none;
  margin: 0.25rem 0 0;
  padding: 0.25rem;
  border: 1px solid var(--borde);
  border-radius: var(--radio-control);
  background: var(--superficie);
  display: grid;
}
.sugerencias button {
  font: inherit;
  color: inherit;
  background: none;
  border: none;
  width: 100%;
  text-align: left;
  padding: 0.4rem 0.5rem;
  cursor: pointer;
  border-radius: 6px;
}
.sugerencias button:hover {
  background: var(--bg);
}
.sugerencias small {
  color: var(--texto-suave);
  margin-left: 0.4rem;
}
.lineas {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.9rem;
}
.lineas th {
  text-align: left;
  color: var(--texto-suave);
  font-weight: 500;
  padding: 0.2rem;
}
.lineas td {
  padding: 0.2rem;
  vertical-align: middle;
}
.lineas small {
  display: block;
}
.corto {
  max-width: 4.5rem;
}
.medio {
  max-width: 7rem;
}
.total {
  margin: 0;
  font-size: 1.2rem;
  font-weight: 700;
  text-align: right;
}
.acciones {
  display: flex;
  gap: 1rem;
  align-items: center;
  flex-wrap: wrap;
}
.acciones a {
  color: var(--accion);
}
.resumen {
  margin: 0;
  display: grid;
  gap: 0.2rem;
}
.resumen div {
  display: flex;
  justify-content: space-between;
}
.resumen dd {
  margin: 0;
}
.fuerte {
  font-weight: 700;
}
.movs {
  margin: 0;
  padding-left: 1rem;
  font-size: 0.9rem;
  color: var(--texto-suave);
}
.venta {
  display: grid;
  gap: 0.3rem;
}
.venta header {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
}
.venta header small {
  display: block;
  color: var(--texto-suave);
}
.venta.anulada {
  opacity: 0.65;
}
.anular {
  display: flex;
  gap: 0.5rem;
  align-items: center;
}
</style>
