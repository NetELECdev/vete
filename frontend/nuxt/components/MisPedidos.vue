<script setup lang="ts">
const api = useApi()
const lista = ref<Pedido[] | null>(null)
const emit = defineEmits<{ vacio: [boolean] }>()
watch(lista, (v) => v && emit('vacio', !v.length))
const error = ref('')
const cancelando = ref<string | null>(null)

async function cargar() {
  try {
    lista.value = await api.get<Pedido[]>('/mis-pedidos')
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudieron cargar'
  }
}

async function cancelar(p: Pedido) {
  error.value = ''
  try {
    const nuevo = await api.post<Pedido>(`/mis-pedidos/${p.id}/cancelar`, {})
    lista.value = (lista.value ?? []).map((x) => (x.id === p.id ? { ...nuevo, negocio: p.negocio } : x))
    cancelando.value = null
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cancelar'
  }
}

onMounted(cargar)
</script>

<template>
  <div class="formulario">
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-if="!lista" class="mensaje">Cargando…</p>
    <p v-else-if="!lista.length" class="mensaje">
      Todavía no hiciste pedidos. Los comercios que toman pedidos online tienen el botón "Agregar" en sus productos.
      <NuxtLink to="/alimentos">Comparar alimentos</NuxtLink>
    </p>
    <article v-for="p in lista ?? []" :key="p.id" class="tarjeta pedido">
      <header>
        <span>
          <strong>#{{ p.numero }} · {{ p.negocio?.nombre }}</strong>
          <small>{{ fechaHora(p.creado_en) }} · {{ p.entrega === 'retiro' ? 'Retiro en el local' : `Envío a ${p.direccion}` }}</small>
        </span>
        <span class="etiqueta" :data-estado="p.estado === 'cancelado' ? 'rechazado' : p.estado === 'nuevo' ? 'pendiente' : 'aprobado'">
          {{ ESTADOS_PEDIDO[p.estado] ?? p.estado }}
        </span>
      </header>
      <ul>
        <li v-for="i in p.items" :key="i.id">{{ i.cantidad }} × {{ i.nombre }} <span>{{ formatoPrecio(i.subtotal) }}</span></li>
        <li v-if="p.descuento_cupon > 0">Cupón {{ p.cupon_codigo }} <span>− {{ formatoPrecio(p.descuento_cupon) }}</span></li>
        <li v-if="p.descuento_puntos > 0">{{ p.puntos_usados }} puntos <span>− {{ formatoPrecio(p.descuento_puntos) }}</span></li>
        <li v-if="p.envio_costo > 0">Envío <span>{{ formatoPrecio(p.envio_costo) }}</span></li>
        <li class="total">Total <span>{{ formatoPrecio(p.total) }}</span></li>
      </ul>
      <small v-if="p.puntos_ganados > 0" class="nota"><Icono nombre="star" /> Sumaste {{ p.puntos_ganados }} puntos con este pedido.</small>
      <small v-if="p.estado === 'cancelado' && p.puntos_usados > 0" class="nota">Te devolvimos los {{ p.puntos_usados }} puntos.</small>
      <small v-if="p.estado === 'cancelado'" class="nota">
        Cancelado {{ p.cancelado_por === 'cliente' ? 'por vos' : 'por el comercio' }}{{ p.motivo_cancelacion ? `: ${p.motivo_cancelacion}` : '' }}
      </small>
      <template v-if="p.estado === 'nuevo'">
        <button v-if="cancelando !== p.id" class="enlace cancelar" type="button" @click="cancelando = p.id">Cancelar pedido</button>
        <span v-else class="cancelar">
          ¿Seguro? <button class="enlace" type="button" @click="cancelar(p)">Sí, cancelar</button>
        </span>
      </template>
      <small v-else-if="['confirmado', 'listo', 'enviado'].includes(p.estado) && p.negocio?.telefono" class="nota">
        ¿Dudas? Llamá al comercio: {{ p.negocio.telefono }}
      </small>
    </article>
  </div>
</template>

<style scoped>
.pedido {
  display: grid;
  gap: 0.4rem;
}
.pedido header {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  align-items: start;
}
.pedido header small {
  display: block;
  color: var(--texto-suave);
}
ul {
  list-style: none;
  padding: 0;
  margin: 0;
  display: grid;
  gap: 0.15rem;
  font-size: 0.9rem;
}
li {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
}
.total {
  font-weight: 700;
}
.nota {
  color: var(--texto-suave);
}
.cancelar,
.cancelar .enlace {
  justify-self: start;
  color: var(--peligro);
  font-size: 0.9rem;
}
</style>
