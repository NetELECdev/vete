<script setup lang="ts">
definePageMeta({ middleware: 'auth', layout: false })

interface Comprobante extends Venta {
  negocio: {
    nombre: string
    direccion: string | null
    localidad: string | null
    provincia: string | null
    telefono: string | null
    email: string | null
    es_prueba: boolean
  }
}

const route = useRoute()
const api = useApi()
const c = ref<Comprobante | null>(null)
const error = ref('')

useHead(() => ({ title: c.value ? `Comprobante ${numeroComprobante(c.value.numero)} · ${c.value.negocio.nombre}` : 'Comprobante · Vete' }))

onMounted(async () => {
  const { pid, vid } = route.params
  if (!esUuid(pid) || !esUuid(vid)) {
    error.value = 'No encontramos ese comprobante'
    return
  }
  try {
    c.value = await api.get<Comprobante>(`/prestadores/${pid}/ventas/${vid}`)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
  }
})

function imprimir() {
  window.print()
}

const fecha = computed(() =>
  c.value
    ? new Date(c.value.creado_en).toLocaleString('es-AR', { dateStyle: 'short', timeStyle: 'short', timeZone: 'America/Argentina/Buenos_Aires' })
    : '',
)
</script>

<template>
  <main class="hoja">
    <p v-if="error">{{ error }}</p>
    <p v-else-if="!c">Cargando…</p>
    <template v-else>
      <div class="botones no-imprimir">
        <button type="button" @click="imprimir">Imprimir</button>
        <NuxtLink :to="`/negocio/${route.params.pid}`">Volver al panel</NuxtLink>
      </div>
      <header>
        <div>
          <h1>{{ c.negocio.nombre }}</h1>
          <p>{{ [c.negocio.direccion, c.negocio.localidad, c.negocio.provincia].filter(Boolean).join(', ') }}</p>
          <p v-if="c.negocio.telefono || c.negocio.email">{{ [c.negocio.telefono, c.negocio.email].filter(Boolean).join(' · ') }}</p>
        </div>
        <div class="numero">
          <strong>COMPROBANTE INTERNO</strong>
          <span>Nº {{ numeroComprobante(c.numero) }}</span>
          <span>{{ fecha }}</span>
        </div>
      </header>
      <p v-if="c.estado === 'anulada'" class="anulado">ANULADO: {{ c.motivo_anulacion }}</p>
      <p v-if="c.cliente_nombre">Cliente: {{ c.cliente_nombre }}</p>
      <table>
        <thead>
          <tr><th>Cant.</th><th>Concepto</th><th class="num">Precio</th><th class="num">Subtotal</th></tr>
        </thead>
        <tbody>
          <tr v-for="i in c.items" :key="i.id">
            <td>{{ i.cantidad }}</td>
            <td>{{ i.descripcion }}</td>
            <td class="num">{{ formatoPrecio(i.precio_unitario) }}</td>
            <td class="num">{{ formatoPrecio(i.subtotal) }}</td>
          </tr>
        </tbody>
        <tfoot>
          <tr v-if="c.descuento > 0"><td colspan="3">Subtotal</td><td class="num">{{ formatoPrecio(c.subtotal) }}</td></tr>
          <tr v-if="c.descuento > 0"><td colspan="3">Descuento</td><td class="num">− {{ formatoPrecio(c.descuento) }}</td></tr>
          <tr class="total"><td colspan="3">TOTAL</td><td class="num">{{ formatoPrecio(c.total) }}</td></tr>
        </tfoot>
      </table>
      <p>Medio de pago: {{ MEDIOS_PAGO[c.medio_pago] }}{{ c.origen === 'pedido' ? ' · Pedido online por Vete' : '' }}</p>
      <p class="legal">
        Documento no válido como factura. Comprobante de uso interno del comercio.
        <template v-if="c.negocio.es_prueba"> Comercio ficticio de prueba.</template>
      </p>
    </template>
  </main>
</template>

<style scoped>
.hoja {
  max-width: 720px;
  margin: 1.5rem auto;
  padding: 1.5rem;
  background: #fff;
  color: #111;
  font-family: var(--fuente);
  border: 1px solid #ddd;
}
.botones {
  display: flex;
  gap: 1rem;
  align-items: center;
  margin-bottom: 1rem;
}
.botones button {
  font: inherit;
  padding: 0.4rem 1rem;
  border-radius: var(--radio-control);
  border: none;
  background: #274e13;
  color: #f4f9ef;
  cursor: pointer;
}
header {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  border-bottom: 2px solid #111;
  padding-bottom: 0.75rem;
  margin-bottom: 0.75rem;
}
h1 {
  margin: 0 0 0.25rem;
  font-size: 1.3rem;
}
header p {
  margin: 0;
  font-size: 0.9rem;
}
.numero {
  display: grid;
  text-align: right;
  font-size: 0.9rem;
}
table {
  width: 100%;
  border-collapse: collapse;
  margin: 0.75rem 0;
  font-size: 0.95rem;
}
th,
td {
  padding: 0.35rem 0.25rem;
  border-bottom: 1px solid #ddd;
  text-align: left;
}
.num {
  text-align: right;
  white-space: nowrap;
}
.total td {
  font-weight: 700;
  font-size: 1.1rem;
  border-bottom: none;
}
.anulado {
  color: #b3261e;
  font-weight: 700;
  border: 2px solid #b3261e;
  padding: 0.4rem;
  text-align: center;
}
.legal {
  font-size: 0.8rem;
  color: #555;
  margin-top: 1.5rem;
}
@media print {
  .no-imprimir {
    display: none;
  }
  .hoja {
    border: none;
    margin: 0;
    max-width: none;
  }
}
</style>
