<script setup lang="ts">
interface Saldo {
  negocio: { id: string; nombre: string; es_prueba: boolean }
  saldo: number
  equivale: number
  minimo_canje: number
  activo: boolean
  ultimos: { id: string; tipo: string; puntos: number; detalle: string | null; creado_en: string }[]
}
const api = useApi()
const lista = ref<Saldo[] | null>(null)
const emit = defineEmits<{ vacio: [boolean] }>()
watch(lista, (v) => v && emit('vacio', !v.length))
const abierto = ref<string | null>(null)

onMounted(async () => {
  lista.value = await api.get<Saldo[]>('/mis-puntos').catch(() => [])
})
</script>

<template>
  <div v-if="lista && lista.length" class="formulario">
    <article v-for="s in lista" :key="s.negocio.id" class="tarjeta saldo">
      <header>
        <span>
          <NuxtLink :to="`/p/${s.negocio.id}`"><strong>{{ s.negocio.nombre }}</strong></NuxtLink>
          <small v-if="s.activo">
            Equivalen a {{ formatoPrecio(s.equivale) }}{{ s.saldo < s.minimo_canje ? ` · se canjean desde ${s.minimo_canje}` : '' }}
          </small>
          <small v-else>El comercio pausó su programa de puntos.</small>
        </span>
        <strong class="numero"><Icono nombre="star" /> {{ s.saldo }}</strong>
      </header>
      <button class="enlace" type="button" @click="abierto = abierto === s.negocio.id ? null : s.negocio.id">
        {{ abierto === s.negocio.id ? 'Ocultar movimientos' : 'Ver movimientos' }}
      </button>
      <ul v-if="abierto === s.negocio.id">
        <li v-for="m in s.ultimos" :key="m.id">
          <span>{{ fechaCorta(m.creado_en) }} · {{ m.detalle || m.tipo }}</span>
          <span :class="{ menos: m.puntos < 0 }">{{ m.puntos > 0 ? '+' : '' }}{{ m.puntos }}</span>
        </li>
      </ul>
    </article>
  </div>
  <p v-else-if="lista" class="mensaje">Todavía no sumaste puntos. Los comercios con programa de puntos te los dan al entregarte un pedido.</p>
  <p v-else class="mensaje">Cargando…</p>
</template>

<style scoped>
.saldo {
  display: grid;
  gap: 0.35rem;
}
.saldo header {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
}
.saldo header a {
  color: var(--accion);
}
.saldo small {
  display: block;
  color: var(--texto-suave);
}
.numero {
  font-size: 1.2rem;
  white-space: nowrap;
}
.enlace {
  justify-self: start;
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
}
.menos {
  color: var(--peligro);
}
</style>
