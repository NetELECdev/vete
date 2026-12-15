<script setup lang="ts">
interface MiPrograma {
  id: string
  titulo: string
  autor: string | null
  hechas: number
  total: number
}
const api = useApi()
const lista = ref<MiPrograma[] | null>(null)
const emit = defineEmits<{ vacio: [boolean] }>()
watch(lista, (v) => v && emit('vacio', !v.length))

onMounted(async () => {
  lista.value = await api.get<MiPrograma[]>('/mis-programas').catch(() => [])
})
</script>

<template>
  <div class="formulario">
    <p v-if="!lista" class="mensaje">Cargando…</p>
    <p v-else-if="!lista.length" class="mensaje">
      Todavía no empezaste ningún programa. Hay programas de adiestramiento paso a paso en <NuxtLink to="/aprender?tipo=programa">Aprender</NuxtLink>.
    </p>
    <NuxtLink v-for="p in lista ?? []" :key="p.id" :to="`/aprender/${p.id}`" class="tarjeta programa">
      <span>
        <strong>{{ p.titulo }}</strong>
        <small>{{ p.autor ?? 'Vete' }} · {{ p.hechas }} de {{ p.total }} lecciones</small>
      </span>
      <span class="barra"><span :style="{ width: `${p.total ? Math.round((p.hechas / p.total) * 100) : 0}%` }" /></span>
    </NuxtLink>
  </div>
</template>

<style scoped>
.programa {
  display: grid;
  gap: 0.4rem;
  color: inherit;
  text-decoration: none;
}
.programa small {
  display: block;
  color: var(--texto-suave);
}
.mensaje a {
  color: var(--accion);
}
.barra {
  display: block;
  height: 8px;
  border-radius: 999px;
  background: var(--borde);
  overflow: hidden;
}
.barra span {
  display: block;
  height: 100%;
  background: var(--acento);
}
</style>
