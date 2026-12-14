<script setup lang="ts">
const props = defineProps<{ prestadorId: string }>()
const lista = ref<Contenido[]>([])
onMounted(async () => {
  lista.value = await useApi().get<Contenido[]>(`/publico/contenidos?prestador_id=${props.prestadorId}`).catch(() => [])
})
</script>

<template>
  <section v-if="lista.length">
    <h2>Escribió en Vete</h2>
    <NuxtLink v-for="c in lista.slice(0, 3)" :key="c.id" :to="`/aprender/${c.id}`" class="tarjeta item">
      <Icono :nombre="ICONO_CONTENIDO[c.tipo]" /> <strong>{{ c.titulo }}</strong>
    </NuxtLink>
    <NuxtLink v-if="lista.length > 3" :to="`/aprender?de=${prestadorId}`" class="mas">Ver los {{ lista.length }}</NuxtLink>
  </section>
</template>

<style scoped>
.item {
  display: block;
  margin-bottom: 0.4rem;
  color: inherit;
  text-decoration: none;
}
.mas {
  color: var(--accion);
}
</style>
