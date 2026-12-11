<script setup lang="ts">
const props = defineProps<{
  prestadorId: string
  retiro: boolean
  envio: boolean
  envioCosto: number
  envioGratisDesde: number | null
  envioZona: string | null
  pedidoMinimo: number
  direccionLocal: string | null
}>()

const route = useRoute()
const api = useApi()
const sesion = useSesion()
const carro = useCarrito()
const entrega = ref<'retiro' | 'envio'>(props.retiro ? 'retiro' : 'envio')
const direccion = ref('')
const telefono = ref('')
const nota = ref('')
const enviando = ref(false)
const error = ref('')
const hecho = ref<Pedido | null>(null)
const conSesion = ref(false)

const items = computed(() => (carro.carrito.value?.prestador_id === props.prestadorId ? carro.carrito.value.items : []))
const costoEnvio = computed(() => {
  if (entrega.value !== 'envio') return 0
  if (props.envioGratisDesde !== null && carro.subtotal.value >= props.envioGratisDesde) return 0
  return Number(props.envioCosto)
})
const total = computed(() => carro.subtotal.value + costoEnvio.value)
const faltaMinimo = computed(() => Math.max(0, Number(props.pedidoMinimo) - carro.subtotal.value))

onMounted(() => {
  carro.cargar()
  conSesion.value = !!sesion.leer()
  telefono.value = sesion.yo.value?.usuario.telefono ?? ''
})

watch(
  () => sesion.yo.value,
  (yo) => {
    if (!telefono.value && yo?.usuario.telefono) telefono.value = yo.usuario.telefono
  },
)

async function confirmar() {
  error.value = ''
  if (entrega.value === 'envio' && (!direccion.value.trim() || !telefono.value.trim())) {
    error.value = 'Para el envío completá la dirección y un teléfono'
    return
  }
  enviando.value = true
  try {
    hecho.value = await api.post<Pedido>('/pedidos', {
      prestador_id: props.prestadorId,
      items: items.value.map((i) => ({ producto_id: i.producto_id, cantidad: i.cantidad })),
      entrega: entrega.value,
      direccion: entrega.value === 'envio' ? direccion.value : null,
      telefono: telefono.value || null,
      nota: nota.value || null,
      total_esperado: total.value,
    })
    carro.vaciar()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo hacer el pedido'
  } finally {
    enviando.value = false
  }
}
</script>

<template>
  <section v-if="hecho" id="carrito" class="tarjeta formulario listo">
    <strong>¡Listo! Hiciste el pedido #{{ hecho.numero }} por {{ formatoPrecio(hecho.total) }}.</strong>
    <span>Te avisamos por email cuando el comercio lo confirme. Lo seguís desde Mi cuenta.</span>
    <NuxtLink class="boton secundario" to="/inicio#pedidos">Ver mis pedidos</NuxtLink>
  </section>

  <section v-else-if="items.length" id="carrito" class="tarjeta formulario">
    <h2>Tu pedido</h2>
    <ul class="items">
      <li v-for="i in items" :key="i.producto_id">
        <span>{{ i.cantidad }} × {{ i.nombre }}</span>
        <span>{{ formatoPrecio(i.precio * i.cantidad) }}</span>
      </li>
    </ul>

    <fieldset class="entrega">
      <legend>Entrega</legend>
      <label v-if="retiro">
        <input v-model="entrega" type="radio" value="retiro" />
        Retiro en el local<template v-if="direccionLocal"> ({{ direccionLocal }})</template>
      </label>
      <label v-if="envio">
        <input v-model="entrega" type="radio" value="envio" />
        Envío a domicilio:
        {{ envioGratisDesde !== null && carro.subtotal.value >= envioGratisDesde ? 'gratis' : formatoPrecio(Number(envioCosto)) }}
      </label>
      <small v-if="envio && envioZona" class="nota">Zona de envío: {{ envioZona }}</small>
      <small v-if="envio && envioGratisDesde !== null && carro.subtotal.value < envioGratisDesde" class="nota">
        Envío gratis desde {{ formatoPrecio(envioGratisDesde) }}.
      </small>
    </fieldset>

    <label v-if="entrega === 'envio'" class="campo">
      Dirección de entrega
      <input v-model="direccion" maxlength="200" placeholder="Calle, número, piso, referencias" />
    </label>
    <label class="campo">
      Teléfono{{ entrega === 'envio' ? '' : ' (opcional)' }}
      <input v-model="telefono" maxlength="30" inputmode="tel" />
    </label>
    <label class="campo">
      Nota para el comercio (opcional)
      <input v-model="nota" maxlength="500" placeholder="Ej.: paso a la tarde" />
    </label>

    <dl class="totales">
      <div><dt>Productos</dt><dd>{{ formatoPrecio(carro.subtotal.value) }}</dd></div>
      <div v-if="entrega === 'envio'"><dt>Envío</dt><dd>{{ costoEnvio ? formatoPrecio(costoEnvio) : 'Gratis' }}</dd></div>
      <div class="total"><dt>Total</dt><dd>{{ formatoPrecio(total) }}</dd></div>
    </dl>
    <small class="nota">Se paga al comercio al retirar o al recibir. Vete no cobra nada.</small>

    <p v-if="faltaMinimo > 0" class="mensaje">El pedido mínimo es {{ formatoPrecio(Number(pedidoMinimo)) }}: te faltan {{ formatoPrecio(faltaMinimo) }}.</p>
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <div class="acciones">
      <button v-if="conSesion" class="boton" type="button" :disabled="enviando || faltaMinimo > 0" @click="confirmar">
        {{ enviando ? 'Enviando…' : 'Hacer pedido' }}
      </button>
      <NuxtLink v-else class="boton" :to="{ path: '/ingresar', query: { volver: `${route.path}#carrito` } }">
        Ingresá para hacer el pedido
      </NuxtLink>
      <button class="enlace" type="button" @click="carro.vaciar()">Vaciar carrito</button>
    </div>
  </section>
</template>

<style scoped>
h2 {
  font-size: 1rem;
  color: var(--accion);
  margin: 0;
}
.listo {
  background: var(--chip-ok-bg);
  color: var(--chip-ok-texto);
  justify-items: start;
}
.items {
  list-style: none;
  padding: 0;
  margin: 0;
  display: grid;
  gap: 0.25rem;
}
.items li,
.totales div {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
}
.entrega {
  border: 1px solid var(--borde);
  border-radius: 8px;
  padding: 0.5rem 0.75rem;
  display: grid;
  gap: 0.35rem;
}
.entrega label {
  display: flex;
  gap: 0.4rem;
  align-items: center;
}
.totales {
  margin: 0;
  display: grid;
  gap: 0.2rem;
}
.totales dd {
  margin: 0;
}
.total {
  font-weight: 700;
  border-top: 1px solid var(--borde);
  padding-top: 0.3rem;
}
.nota {
  color: var(--texto-suave);
}
.acciones {
  display: flex;
  gap: 1rem;
  align-items: center;
}
</style>
