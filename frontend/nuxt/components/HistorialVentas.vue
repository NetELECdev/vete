<script setup lang="ts">
interface Listado {
  desde: string
  hasta: string
  total: number
  por_medio: { medio: string; nombre: string; total: number }[]
  ventas: Venta[]
  cantidad: number
}
interface Sesion {
  id: string
  abierta_en: string
  cerrada_en: string
  monto_inicial: number
  efectivo_esperado: number | null
  monto_contado: number | null
  notas: string | null
  quien: { nombre: string | null; email: string | null } | null
}

const props = defineProps<{ prestadorId: string }>()
const api = useApi()
const sesion = useSesion()
const hoy = new Date()
const desde = ref(fechaLocal(new Date(hoy.getFullYear(), hoy.getMonth(), 1)))
const hasta = ref(fechaLocal(hoy))
const datos = ref<Listado | null>(null)
const cierres = ref<Sesion[]>([])
const error = ref('')
const exportando = ref(false)

async function cargar() {
  error.value = ''
  try {
    const q = new URLSearchParams({ desde: desde.value, hasta: hasta.value })
    const [d, c] = await Promise.all([
      api.get<Listado>(`/prestadores/${props.prestadorId}/ventas?${q}`),
      api.get<Sesion[]>(`/prestadores/${props.prestadorId}/caja/sesiones`),
    ])
    datos.value = d
    cierres.value = c
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
  }
}

async function exportar() {
  exportando.value = true
  try {
    const token = await sesion.tokenVigente()
    const q = new URLSearchParams({ desde: desde.value, hasta: hasta.value })
    const res = await fetch(`${useRuntimeConfig().public.apiBase}/prestadores/${props.prestadorId}/ventas-exportar?${q}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    })
    if (!res.ok) throw new Error('No se pudo exportar')
    const url = URL.createObjectURL(await res.blob())
    const a = document.createElement('a')
    a.href = url
    a.download = `ventas-${desde.value}-a-${hasta.value}.csv`
    a.click()
    URL.revokeObjectURL(url)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo exportar'
  } finally {
    exportando.value = false
  }
}

const diferencia = (s: Sesion) =>
  s.monto_contado === null || s.efectivo_esperado === null ? null : Number(s.monto_contado) - Number(s.efectivo_esperado)

watch([desde, hasta], cargar)
onMounted(cargar)
</script>

<template>
  <div class="formulario">
    <div class="fila">
      <label class="campo">
        Desde
        <input v-model="desde" type="date" />
      </label>
      <label class="campo">
        Hasta
        <input v-model="hasta" type="date" />
      </label>
    </div>
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <template v-if="datos">
      <div class="tarjeta">
        <dl class="resumen">
          <div v-for="m in datos.por_medio" :key="m.medio"><dt>{{ m.nombre }}</dt><dd>{{ formatoPrecio(m.total) }}</dd></div>
          <div class="fuerte"><dt>Total ({{ datos.cantidad }} comprobantes)</dt><dd>{{ formatoPrecio(datos.total) }}</dd></div>
        </dl>
        <button class="boton secundario" type="button" :disabled="exportando || !datos.cantidad" @click="exportar">
          {{ exportando ? 'Exportando…' : 'Descargar para Excel (CSV)' }}
        </button>
      </div>
      <ul class="lista">
        <li v-for="v in datos.ventas" :key="v.id" :class="{ anulada: v.estado === 'anulada' }">
          <NuxtLink :to="`/comprobante/${prestadorId}/${v.id}`" target="_blank">Nº {{ numeroComprobante(v.numero) }}</NuxtLink>
          <span>{{ fechaHora(v.creado_en) }} · {{ MEDIOS_PAGO[v.medio_pago] }}{{ v.estado === 'anulada' ? ' · anulada' : '' }}</span>
          <strong>{{ formatoPrecio(v.total) }}</strong>
        </li>
      </ul>
      <small v-if="datos.cantidad > datos.ventas.length" class="nota">
        Se muestran los últimos {{ datos.ventas.length }}. El CSV trae todos.
      </small>
    </template>

    <h3>Cierres de caja</h3>
    <p v-if="!cierres.length" class="mensaje">Todavía no cerraste ninguna caja.</p>
    <ul class="lista">
      <li v-for="s in cierres" :key="s.id">
        <span>{{ fechaHora(s.cerrada_en) }}</span>
        <span>
          Esperado {{ formatoPrecio(s.efectivo_esperado) }} · contado {{ formatoPrecio(s.monto_contado) }}
          <small v-if="s.notas"> · {{ s.notas }}</small>
        </span>
        <strong :class="{ mal: diferencia(s) }">
          {{ diferencia(s) ? formatoPrecio(diferencia(s)) : 'OK' }}
        </strong>
      </li>
    </ul>
  </div>
</template>

<style scoped>
h3 {
  font-size: 1rem;
  color: var(--accion);
  margin: 0.5rem 0 0;
}
.resumen {
  margin: 0 0 0.75rem;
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
.lista {
  list-style: none;
  padding: 0;
  margin: 0;
  display: grid;
  gap: 0.3rem;
  font-size: 0.9rem;
}
.lista li {
  display: grid;
  grid-template-columns: auto 1fr auto;
  gap: 0.75rem;
  padding: 0.4rem 0.6rem;
  background: var(--superficie);
  border: 1px solid var(--borde);
  border-radius: var(--radio-control);
}
.lista a {
  color: var(--accion);
  font-weight: 600;
}
.anulada {
  opacity: 0.6;
}
.mal {
  color: var(--peligro);
}
.nota {
  color: var(--texto-suave);
}
</style>
