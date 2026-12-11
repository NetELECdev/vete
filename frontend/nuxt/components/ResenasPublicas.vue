<script setup lang="ts">
interface Resena {
  id: string
  puntaje: number
  comentario: string | null
  respuesta: string | null
  creado_en: string
  autor: string
}
const props = defineProps<{ prestadorId: string; nombre: string }>()
const api = useApi()
const items = ref<Resena[]>([])
const resumen = ref<{ promedio: number | null; cantidad: number } | null>(null)
const pagina = ref(1)
const hayMas = ref(false)

async function cargar() {
  const r = await api
    .get<{ promedio: number | null; cantidad: number; items: Resena[]; hay_mas: boolean }>(
      `/publico/prestadores/${props.prestadorId}/resenas?pagina=${pagina.value}`,
    )
    .catch(() => null)
  if (!r) return
  resumen.value = { promedio: r.promedio, cantidad: r.cantidad }
  items.value.push(...r.items)
  hayMas.value = r.hay_mas
}

function verMas() {
  pagina.value++
  cargar()
}
onMounted(cargar)
</script>

<template>
  <section v-if="resumen" class="formulario">
    <h2>Opiniones</h2>
    <p v-if="!resumen.cantidad" class="mensaje">Todavía nadie opinó sobre {{ nombre }}. Las opiniones son solo de quienes tuvieron un turno atendido.</p>
    <template v-else>
      <p class="resumen">
        <strong>{{ String(resumen.promedio).replace('.', ',') }}</strong>
        <Estrellas :valor="resumen.promedio" />
        <span>{{ resumen.cantidad }} {{ resumen.cantidad === 1 ? 'opinión' : 'opiniones' }} de turnos atendidos</span>
      </p>
      <article v-for="r in items" :key="r.id" class="tarjeta opinion">
        <header>
          <Estrellas :valor="r.puntaje" />
          <small>{{ r.autor }} · {{ fechaCorta(r.creado_en) }}</small>
        </header>
        <p v-if="r.comentario">{{ r.comentario }}</p>
        <p v-if="r.respuesta" class="respuesta"><b>Respuesta de {{ nombre }}:</b> {{ r.respuesta }}</p>
      </article>
      <button v-if="hayMas" class="boton secundario" type="button" @click="verMas">Ver más opiniones</button>
    </template>
  </section>
</template>

<style scoped>
h2 {
  font-size: 1.1rem;
  margin: 1rem 0 0;
}
.resumen {
  display: flex;
  gap: 0.5rem;
  align-items: center;
  flex-wrap: wrap;
  margin: 0;
}
.resumen strong {
  font-size: 1.5rem;
}
.resumen span {
  color: var(--texto-suave);
  font-size: 0.9rem;
}
.opinion header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
}
.opinion header small {
  color: var(--texto-suave);
}
.opinion p {
  margin: 0.4rem 0 0;
  white-space: pre-line;
}
.respuesta {
  padding-left: 0.75rem;
  border-left: 3px solid var(--acento-suave);
  color: var(--texto-suave);
  font-size: 0.9rem;
}
</style>
