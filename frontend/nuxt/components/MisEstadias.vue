<script setup lang="ts">
interface Estadia {
  id: string
  desde: string
  hasta: string
  unidades: number
  precio_total: number | null
  estado: string
  notas: string | null
  respuesta: string | null
  cancelada_por: string | null
  servicio: { nombre: string; unidad_precio: string } | null
  mascota: { nombre: string } | null
  negocio: { id: string; nombre: string; telefono: string | null; es_prueba: boolean } | null
}
const api = useApi()
const lista = ref<Estadia[] | null>(null)
const error = ref('')
const cancelando = ref<string | null>(null)
const hoy = fechaLocal(new Date())

async function cargar() {
  lista.value = await api.get<Estadia[]>('/mis-estadias').catch((e) => {
    error.value = e instanceof Error ? e.message : 'No se pudieron cargar'
    return []
  })
}

async function cancelar(e: Estadia) {
  error.value = ''
  try {
    await api.post(`/mis-estadias/${e.id}/cancelar`)
    cancelando.value = null
    await cargar()
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'No se pudo cancelar'
  }
}

const sePuedeCancelar = (e: Estadia) => e.estado === 'pedida' || (e.estado === 'confirmada' && e.desde > hoy)

onMounted(cargar)
</script>

<template>
  <div class="formulario">
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-if="!lista" class="mensaje">Cargando…</p>
    <p v-else-if="!lista.length" class="mensaje">
      No tenés reservas de alojamiento ni guardería. Buscá cuidadores en
      <NuxtLink to="/explorar">Explorar</NuxtLink>.
    </p>
    <article v-for="e in lista ?? []" :key="e.id" class="tarjeta estadia">
      <header>
        <span>
          <strong>{{ e.mascota?.nombre }} · {{ e.servicio?.nombre }}</strong>
          <small>
            <NuxtLink :to="`/p/${e.negocio?.id}`">{{ e.negocio?.nombre }}</NuxtLink> ·
            {{ fechaCorta(e.desde) }} al {{ fechaCorta(e.hasta) }}
            <template v-if="e.precio_total !== null"> · {{ formatoPrecio(e.precio_total) }}</template>
          </small>
        </span>
        <span
          class="etiqueta"
          :data-estado="['rechazada', 'cancelada'].includes(e.estado) ? 'rechazado' : e.estado === 'pedida' ? 'pendiente' : 'aprobado'"
        >
          {{ ESTADOS_ESTADIA[e.estado] ?? e.estado }}
        </span>
      </header>
      <small v-if="e.respuesta" class="nota">Mensaje del lugar: "{{ e.respuesta }}"</small>
      <small v-if="e.estado === 'cancelada'" class="nota">Cancelada {{ e.cancelada_por === 'tutor' ? 'por vos' : 'por el lugar' }}.</small>
      <template v-if="sePuedeCancelar(e)">
        <button v-if="cancelando !== e.id" class="enlace cancelar" type="button" @click="cancelando = e.id">Cancelar reserva</button>
        <span v-else class="cancelar">
          ¿Seguro? <button class="enlace" type="button" @click="cancelar(e)">Sí, cancelar</button>
        </span>
      </template>
      <small v-else-if="e.estado === 'confirmada' && e.negocio?.telefono" class="nota">Contacto: {{ e.negocio.telefono }}</small>
    </article>
  </div>
</template>

<style scoped>
.estadia {
  display: grid;
  gap: 0.35rem;
}
.estadia header {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  align-items: start;
}
.estadia header small {
  display: block;
  color: var(--texto-suave);
}
.estadia header a {
  color: var(--accion);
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
