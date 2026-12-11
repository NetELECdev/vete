<script setup lang="ts">
const props = defineProps<{ prestadorId: string }>()
const api = useApi()
const lista = ref<ProductoPublico[] | null>(null)
const error = ref('')
const categoria = ref('')
const filtro = ref('')

const categorias = computed(() => [...new Set((lista.value ?? []).map((p) => p.categoria))])
const visibles = computed(() => {
  const q = filtro.value.trim().toLowerCase()
  return (lista.value ?? []).filter(
    (p) => (!categoria.value || p.categoria === categoria.value) && (!q || `${p.nombre} ${p.marca ?? ''}`.toLowerCase().includes(q)),
  )
})

onMounted(async () => {
  try {
    lista.value = await api.get<ProductoPublico[]>(`/publico/prestadores/${props.prestadorId}/productos`)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudieron cargar los productos'
  }
})
</script>

<template>
  <section>
    <h2>Productos</h2>
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-else-if="!lista" class="mensaje">Cargando…</p>
    <template v-else>
      <div v-if="lista.length > 6" class="filtros">
        <input v-model="filtro" placeholder="Buscar producto" aria-label="Buscar producto" />
        <div class="chips">
          <button type="button" :class="{ activa: !categoria }" @click="categoria = ''">Todo</button>
          <button v-for="c in categorias" :key="c" type="button" :class="{ activa: categoria === c }" @click="categoria = c">
            {{ CATEGORIAS_PRODUCTO[c] ?? c }}
          </button>
        </div>
      </div>
      <ul class="productos">
        <li v-for="p in visibles" :key="p.id" class="tarjeta" :class="{ agotado: !p.disponible }">
          <div>
            <strong>{{ p.nombre }}</strong>
            <small>
              {{ [p.marca, p.etapa ? ETAPAS_VIDA[p.etapa] : null].filter(Boolean).join(' · ') }}
              <template v-if="p.proteina_pct !== null"> · Proteína {{ numeroAR(p.proteina_pct) }}%</template>
              <template v-if="p.grasa_pct !== null"> · Grasa {{ numeroAR(p.grasa_pct) }}%</template>
            </small>
            <small v-if="p.precio_kg">{{ formatoPrecio(p.precio_kg) }} el kg</small>
          </div>
          <div class="precio">
            <s v-if="p.en_oferta">{{ formatoPrecio(p.precio) }}</s>
            <strong>{{ formatoPrecio(p.precio_final) }}</strong>
            <span v-if="p.en_oferta" class="etiqueta oferta">
              Oferta<template v-if="p.oferta_hasta"> hasta {{ fechaCorta(p.oferta_hasta) }}</template>
            </span>
            <small v-if="!p.disponible" class="sin">Sin stock</small>
            <small v-else-if="p.ultimas" class="sin">Últimas unidades</small>
          </div>
        </li>
      </ul>
      <small class="nota">Precios informados por el comercio. Confirmalos antes de comprar.</small>
    </template>
  </section>
</template>

<style scoped>
h2 {
  font-size: 1rem;
  color: var(--texto-suave);
  margin: 1.5rem 0 0.5rem;
}
.filtros {
  display: grid;
  gap: 0.5rem;
  margin-bottom: 0.5rem;
}
.filtros input {
  font: inherit;
  padding: 0.45rem 0.6rem;
  border: 1px solid var(--borde);
  border-radius: 8px;
  background: var(--superficie);
  color: var(--texto);
}
.chips {
  display: flex;
  gap: 0.35rem;
  flex-wrap: wrap;
}
.chips button {
  font: inherit;
  font-size: 0.85rem;
  padding: 0.2rem 0.7rem;
  border-radius: 999px;
  border: 1px solid var(--borde);
  background: var(--superficie);
  color: var(--texto-suave);
  cursor: pointer;
}
.chips button.activa {
  background: var(--acento-suave);
  color: var(--destacado-texto);
  font-weight: 600;
}
.productos {
  list-style: none;
  padding: 0;
  margin: 0;
  display: grid;
  gap: 0.5rem;
}
.productos li {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
}
.productos small {
  display: block;
  color: var(--texto-suave);
}
.agotado {
  opacity: 0.6;
}
.precio {
  display: grid;
  justify-items: end;
  align-content: start;
  gap: 0.15rem;
  white-space: nowrap;
}
.precio s {
  color: var(--texto-suave);
  font-size: 0.85rem;
}
.oferta {
  background: var(--destacado);
  color: var(--destacado-texto);
}
.sin {
  color: var(--aviso);
}
.nota {
  display: block;
  margin-top: 0.5rem;
  color: var(--texto-suave);
}
</style>
