<script setup lang="ts">
const api = useApi()
const lista = ref<MiAviso[] | null>(null)
const emit = defineEmits<{ vacio: [boolean] }>()
watch(lista, (v) => v && emit('vacio', !v.length))

const ESTADOS: Record<string, [string, string]> = {
  activa: ['Activo', 'pendiente'],
  resuelta: ['Resuelto', 'aprobado'],
  oculta: ['Oculto', 'rechazado'],
}

onMounted(async () => {
  lista.value = await api.get<MiAviso[]>('/mis-perdidas').catch(() => [])
})
</script>

<template>
  <div class="formulario">
    <p v-if="!lista" class="mensaje">Cargando…</p>
    <p v-else-if="!lista.length" class="mensaje">
      No publicaste avisos. Si se pierde una mascota o encontrás una, publicalo en
      <NuxtLink to="/perdidas">Perdidas y encontradas</NuxtLink>.
    </p>
    <NuxtLink v-for="a in lista ?? []" :key="a.id" :to="`/perdidas/${a.id}`" class="tarjeta aviso">
      <span>
        <strong>{{ tituloAviso(a) }}</strong>
        <small>{{ a.zona }} · {{ fechaAviso(a.ocurrido_el) }} · {{ a.contactos.length }} mensaje(s)</small>
      </span>
      <span class="etiqueta" :data-estado="ESTADOS[a.estado]?.[1]">{{ ESTADOS[a.estado]?.[0] }}</span>
    </NuxtLink>
  </div>
</template>

<style scoped>
.aviso {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  align-items: center;
  color: inherit;
  text-decoration: none;
}
.mensaje a {
  color: var(--accion);
}
.aviso small {
  display: block;
  color: var(--texto-suave);
}
</style>
