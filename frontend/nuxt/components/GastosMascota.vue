<script setup lang="ts">
interface Gasto {
  id: string
  categoria: string
  descripcion: string | null
  monto: number
  moneda: string
  fecha: string
  mio: boolean
  quien: { nombre: string | null } | null
}
type Totales = Record<string, number>
interface Resumen {
  desde: string
  hasta: string
  gastos: Gasto[]
  total: Totales
  por_categoria: ({ categoria: string } & Totales)[]
  por_mes: ({ mes: string } & Totales)[]
}
const props = defineProps<{ mascotaId: string; nombreMascota: string; soyTitular: boolean }>()
const api = useApi()
const sesion = useSesion()
const base = computed(() => `/mis-mascotas/${props.mascotaId}/gastos`)
const CATEGORIAS: Record<string, string> = {
  veterinaria: 'Veterinaria',
  alimento: 'Alimento',
  medicamentos: 'Medicamentos',
  higiene: 'Higiene y peluquería',
  accesorios: 'Accesorios',
  guarderia: 'Guardería',
  paseos: 'Paseos',
  seguro: 'Seguro',
  otros: 'Otros',
}
const hoy = fechaLocal(new Date())
const periodo = reactive({ desde: `${hoy.slice(0, 4)}-01-01`, hasta: hoy })
const r = ref<Resumen | null>(null)
const error = ref('')
const editando = ref<Gasto | null>(null)
const guardando = ref(false)
const exportando = ref(false)
const vacio = () => ({ categoria: 'alimento', descripcion: '', monto: '', moneda: 'ARS', fecha: hoy })
const f = reactive(vacio())

const dinero = (n: number, moneda = 'ARS') =>
  new Intl.NumberFormat('es-AR', { style: 'currency', currency: moneda, maximumFractionDigits: 0 }).format(n)
const mesTexto = (m: string) => new Date(`${m}-15T12:00:00`).toLocaleDateString('es-AR', { month: 'short', year: '2-digit' })
const maxMes = computed(() => Math.max(1, ...(r.value?.por_mes ?? []).map((m) => m.ARS ?? 0)))
const maxCat = computed(() => Math.max(1, ...(r.value?.por_categoria ?? []).map((c) => c.ARS ?? 0)))

async function cargar() {
  error.value = ''
  try {
    r.value = await api.get<Resumen>(`${base.value}?desde=${periodo.desde}&hasta=${periodo.hasta}`)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudieron cargar los gastos'
  }
}

function editar(g: Gasto) {
  editando.value = g
  Object.assign(f, { categoria: g.categoria, descripcion: g.descripcion ?? '', monto: String(g.monto).replace('.', ','), moneda: g.moneda, fecha: g.fecha })
}

function cancelar() {
  editando.value = null
  Object.assign(f, vacio())
}

async function guardar() {
  const monto = Number(f.monto.replace(/\./g, '').replace(',', '.'))
  if (!(monto > 0)) {
    error.value = 'Revisá el monto'
    return
  }
  guardando.value = true
  error.value = ''
  const cuerpo = { categoria: f.categoria, descripcion: f.descripcion.trim() || null, monto, moneda: f.moneda, fecha: f.fecha }
  try {
    if (editando.value) await api.put(`${base.value}/${editando.value.id}`, cuerpo)
    else await api.post(base.value, cuerpo)
    cancelar()
    await cargar()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo guardar'
  } finally {
    guardando.value = false
  }
}

async function borrar(g: Gasto) {
  try {
    await api.pedir(`${base.value}/${g.id}`, { method: 'DELETE' })
    if (editando.value?.id === g.id) cancelar()
    await cargar()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo borrar'
  }
}

async function exportar(todas: boolean) {
  exportando.value = true
  error.value = ''
  try {
    const token = await sesion.tokenVigente()
    const q = new URLSearchParams({ desde: periodo.desde, hasta: periodo.hasta })
    if (!todas) q.set('mascota_id', props.mascotaId)
    const res = await fetch(`${useRuntimeConfig().public.apiBase}/mis-gastos/exportar?${q}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    })
    if (!res.ok) throw new Error('No se pudo exportar')
    const url = URL.createObjectURL(await res.blob())
    const a = document.createElement('a')
    a.href = url
    a.download = `gastos-${todas ? 'todas' : props.nombreMascota.toLowerCase().replace(/[^a-z0-9]+/g, '-')}-${periodo.desde}-a-${periodo.hasta}.csv`
    a.click()
    URL.revokeObjectURL(url)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo exportar'
  } finally {
    exportando.value = false
  }
}

onMounted(cargar)
</script>

<template>
  <section class="formulario">
    <form class="tarjeta formulario" @submit.prevent="guardar">
      <h3>{{ editando ? 'Editar gasto' : 'Anotar un gasto' }}</h3>
      <div class="fila">
        <label class="campo">
          Categoría
          <select v-model="f.categoria">
            <option v-for="(c, k) in CATEGORIAS" :key="k" :value="k">{{ c }}</option>
          </select>
        </label>
        <label class="campo">
          Monto
          <input v-model="f.monto" required inputmode="decimal" placeholder="15.000" />
        </label>
        <label class="campo corto">
          Moneda
          <select v-model="f.moneda">
            <option value="ARS">$</option>
            <option value="USD">US$</option>
          </select>
        </label>
      </div>
      <div class="fila">
        <label class="campo">
          Detalle (opcional)
          <input v-model="f.descripcion" maxlength="200" placeholder="Ej.: bolsa de 15 kg" />
        </label>
        <label class="campo">
          Fecha
          <input v-model="f.fecha" type="date" :max="hoy" required />
        </label>
      </div>
      <div class="acciones">
        <button class="boton" :disabled="guardando">{{ guardando ? 'Guardando…' : 'Guardar' }}</button>
        <button v-if="editando" class="enlace" type="button" @click="cancelar">Cancelar</button>
      </div>
    </form>

    <div class="periodo">
      <label class="campo">
        Desde
        <input v-model="periodo.desde" type="date" :max="periodo.hasta" @change="cargar" />
      </label>
      <label class="campo">
        Hasta
        <input v-model="periodo.hasta" type="date" :min="periodo.desde" :max="hoy" @change="cargar" />
      </label>
    </div>
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-if="!r" class="mensaje">Cargando…</p>
    <template v-else>
      <div class="tarjeta total">
        <span>Total del período</span>
        <strong>{{ dinero(r.total.ARS ?? 0) }}</strong>
        <small v-if="r.total.USD">y {{ dinero(r.total.USD, 'USD') }}</small>
      </div>

      <template v-if="r.gastos.length">
        <div class="tarjeta">
          <h3>Por categoría</h3>
          <div v-for="c in r.por_categoria" :key="c.categoria" class="barra">
            <span class="etq">{{ CATEGORIAS[c.categoria] }}</span>
            <span class="pista"><span class="relleno" :style="{ width: `${((c.ARS ?? 0) / maxCat) * 100}%` }" /></span>
            <span class="valor">{{ dinero(c.ARS ?? 0) }}</span>
          </div>
        </div>
        <div v-if="r.por_mes.length > 1" class="tarjeta">
          <h3>Por mes</h3>
          <div v-for="m in r.por_mes" :key="m.mes" class="barra">
            <span class="etq">{{ mesTexto(m.mes) }}</span>
            <span class="pista"><span class="relleno" :style="{ width: `${((m.ARS ?? 0) / maxMes) * 100}%` }" /></span>
            <span class="valor">{{ dinero(m.ARS ?? 0) }}</span>
          </div>
        </div>
        <small v-if="r.total.USD" class="nota">Los gráficos suman solo pesos.</small>

        <div class="acciones">
          <button class="boton secundario" type="button" :disabled="exportando" @click="exportar(false)">Exportar a Excel</button>
          <button class="enlace" type="button" :disabled="exportando" @click="exportar(true)">Exportar todas mis mascotas</button>
        </div>

        <table class="tabla">
          <thead>
            <tr><th>Fecha</th><th>Qué</th><th>Monto</th><th></th></tr>
          </thead>
          <tbody>
            <tr v-for="g in r.gastos" :key="g.id">
              <td>{{ fechaCorta(g.fecha) }}</td>
              <td>
                {{ CATEGORIAS[g.categoria] }}{{ g.descripcion ? ` · ${g.descripcion}` : '' }}
                <small v-if="!g.mio && g.quien?.nombre" class="quien">{{ g.quien.nombre }}</small>
              </td>
              <td class="num">{{ dinero(Number(g.monto), g.moneda) }}</td>
              <td class="acc">
                <template v-if="g.mio || soyTitular">
                  <button class="enlace" type="button" @click="editar(g)">editar</button>
                  <button class="enlace" type="button" @click="borrar(g)">borrar</button>
                </template>
              </td>
            </tr>
          </tbody>
        </table>
      </template>
      <p v-else class="mensaje">No hay gastos anotados en este período.</p>
    </template>
  </section>
</template>

<style scoped>
h3 {
  margin: 0 0 0.5rem;
  font-size: 1rem;
  color: var(--accion);
}
.corto {
  max-width: 6rem;
}
.acciones {
  display: flex;
  gap: 1rem;
  align-items: center;
  flex-wrap: wrap;
}
.periodo {
  display: flex;
  gap: 0.75rem;
}
.total {
  display: flex;
  align-items: baseline;
  gap: 0.75rem;
  flex-wrap: wrap;
  border-left: 4px solid var(--destacado);
}
.total strong {
  font-size: 1.4rem;
}
.total small,
.nota,
.quien {
  color: var(--texto-suave);
}
.quien {
  display: block;
  font-size: 0.8rem;
}
.barra {
  display: grid;
  grid-template-columns: 9rem 1fr auto;
  gap: 0.5rem;
  align-items: center;
  font-size: 0.9rem;
  margin: 0.25rem 0;
}
.pista {
  height: 0.7rem;
  background: var(--bg);
  border-radius: 999px;
  overflow: hidden;
}
.relleno {
  display: block;
  height: 100%;
  background: var(--acento);
  border-radius: 999px;
}
.valor {
  font-variant-numeric: tabular-nums;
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
  vertical-align: top;
}
.tabla th {
  color: var(--texto-suave);
  font-weight: 600;
}
.num {
  text-align: right;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}
.acc {
  white-space: nowrap;
}
.acc .enlace + .enlace {
  margin-left: 0.5rem;
}
@media (max-width: 480px) {
  .barra {
    grid-template-columns: 6rem 1fr auto;
  }
}
</style>
