<script setup lang="ts">
useHead({ title: 'Comparar alimentos · Vete' })

const api = useApi()
const especie = ref('perro')
const etapa = ref('')
const q = ref('')
const orden = ref<'precio_kg' | 'proteina' | 'grasa' | 'proteina_por_mil'>('precio_kg')
const items = ref<ProductoPublico[]>([])
const pagina = ref(1)
const hayMas = ref(false)
const total = ref(0)
const cargando = ref(false)
const error = ref('')
const buscado = ref(false)

const ORDENES: Record<string, string> = {
  precio_kg: 'Más barato por kg',
  proteina_por_mil: 'Más proteína por cada $1000',
  proteina: 'Más proteína',
  grasa: 'Menos grasa',
}

async function buscar(mas = false) {
  cargando.value = true
  error.value = ''
  const siguiente = mas ? pagina.value + 1 : 1
  const params = new URLSearchParams({ orden: orden.value, pagina: String(siguiente) })
  if (especie.value) params.set('especie', especie.value)
  if (etapa.value) params.set('etapa', etapa.value)
  if (q.value.trim()) params.set('q', q.value.trim())
  try {
    const r = await api.get<{ items: ProductoPublico[]; hay_mas: boolean; total: number }>(`/publico/alimentos?${params}`)
    items.value = mas ? [...items.value, ...r.items] : r.items
    pagina.value = siguiente
    hayMas.value = r.hay_mas
    total.value = r.total
    buscado.value = true
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo buscar'
  } finally {
    cargando.value = false
  }
}

watch([especie, etapa, orden], () => buscar())
onMounted(() => buscar())
</script>

<template>
  <main class="pagina">
    <h1>Comparar alimentos</h1>
    <p class="mensaje subtitulo">Precio por kilo, proteína y grasa de los alimentos que cargan los comercios de Vete.</p>

    <form class="tarjeta filtros" @submit.prevent="buscar()">
      <div class="fila">
        <label class="campo">
          Para
          <select v-model="especie">
            <option value="">Todas</option>
            <option value="perro">Perro</option>
            <option value="gato">Gato</option>
          </select>
        </label>
        <label class="campo">
          Etapa
          <select v-model="etapa">
            <option value="">Todas</option>
            <option value="cachorro">Cachorro</option>
            <option value="adulto">Adulto</option>
            <option value="senior">Senior</option>
          </select>
        </label>
        <label class="campo">
          Ordenar
          <select v-model="orden">
            <option v-for="(t, k) in ORDENES" :key="k" :value="k">{{ t }}</option>
          </select>
        </label>
      </div>
      <div class="buscar">
        <input v-model="q" maxlength="60" placeholder="Marca o nombre" aria-label="Marca o nombre" />
        <button class="boton" :disabled="cargando">Buscar</button>
      </div>
    </form>

    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-else-if="cargando && !items.length" class="mensaje">Buscando…</p>
    <p v-else-if="buscado && !items.length" class="mensaje">No hay alimentos cargados con esos filtros.</p>
    <p v-else-if="items.length" class="mensaje">{{ total }} alimento{{ total === 1 ? '' : 's' }}</p>

    <ol class="resultados">
      <li v-for="p in items" :key="p.id" class="tarjeta">
        <div class="arriba">
          <div>
            <strong>{{ p.nombre }}</strong>
            <small>{{ [p.marca, p.etapa ? ETAPAS_VIDA[p.etapa] : null, p.presentacion_kg ? `${numeroAR(p.presentacion_kg, 2)} kg` : null].filter(Boolean).join(' · ') }}</small>
          </div>
          <div class="precio">
            <strong>{{ formatoPrecio(p.precio_final) }}</strong>
            <span v-if="p.en_oferta" class="etiqueta oferta">Oferta</span>
          </div>
        </div>
        <dl class="datos">
          <div><dt>$ por kg</dt><dd>{{ p.precio_kg ? formatoPrecio(p.precio_kg) : '—' }}</dd></div>
          <div><dt>Proteína</dt><dd>{{ p.proteina_pct !== null ? `${numeroAR(p.proteina_pct)}%` : '—' }}</dd></div>
          <div><dt>Grasa</dt><dd>{{ p.grasa_pct !== null ? `${numeroAR(p.grasa_pct)}%` : '—' }}</dd></div>
          <div><dt>Proteína c/ $1000</dt><dd>{{ p.proteina_por_mil !== null ? `${numeroAR(p.proteina_por_mil, 0)} g` : '—' }}</dd></div>
        </dl>
        <p v-if="p.negocio" class="negocio">
          En <NuxtLink :to="`/p/${p.negocio.id}`">{{ p.negocio.nombre }}</NuxtLink>
          <template v-if="p.negocio.localidad"> · {{ p.negocio.localidad }}</template>
          <span v-if="p.negocio.es_prueba" class="etiqueta" data-estado="pendiente">Comercio de prueba</span>
          <small v-if="p.ultimas"> · Últimas unidades</small>
        </p>
      </li>
    </ol>
    <button v-if="hayMas" class="boton secundario" type="button" :disabled="cargando" @click="buscar(true)">Ver más</button>

    <p class="nota">
      Los porcentajes y precios los informa cada comercio. La proteína y la grasa son las del envase (materia tal cual);
      para elegir el alimento adecuado consultá con tu veterinario.
    </p>
  </main>
</template>

<style scoped>
.subtitulo {
  color: var(--texto-suave);
  margin: -0.75rem 0 1rem;
}
.filtros {
  display: grid;
  gap: 0.5rem;
  margin-bottom: 1rem;
}
.buscar {
  display: flex;
  gap: 0.5rem;
}
.buscar input {
  flex: 1;
  font: inherit;
  padding: 0.45rem 0.6rem;
  border: 1px solid var(--borde);
  border-radius: var(--radio-control);
  background: var(--superficie);
  color: var(--texto);
}
.resultados {
  list-style: none;
  padding: 0;
  margin: 0 0 1rem;
  display: grid;
  gap: 0.6rem;
}
.arriba {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
}
.arriba small {
  display: block;
  color: var(--texto-suave);
}
.precio {
  display: grid;
  justify-items: end;
  gap: 0.2rem;
  white-space: nowrap;
}
.oferta {
  background: var(--destacado);
  color: var(--destacado-texto);
}
.datos {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 0.5rem;
  margin: 0.6rem 0 0.4rem;
}
.datos div {
  background: var(--bg);
  border-radius: var(--radio-control);
  padding: 0.35rem 0.5rem;
}
.datos dt {
  font-size: 0.75rem;
  color: var(--texto-suave);
}
.datos dd {
  margin: 0;
  font-weight: 600;
}
.negocio {
  margin: 0;
  font-size: 0.9rem;
  display: flex;
  gap: 0.35rem;
  align-items: center;
  flex-wrap: wrap;
}
.negocio a {
  color: var(--accion);
  font-weight: 600;
}
.nota {
  font-size: 0.85rem;
  color: var(--texto-suave);
}
@media (max-width: 520px) {
  .datos {
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>
