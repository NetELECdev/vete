<script setup lang="ts">
interface MiAporte extends AporteCampana {
  campana: { id: string; titulo: string; organiza: { id: string; nombre: string } | null } | null
}
const api = useApi()
const lista = ref<MiAporte[] | null>(null)
const emit = defineEmits<{ vacio: [boolean] }>()
watch(lista, (v) => v && emit('vacio', !v.length))

onMounted(async () => {
  lista.value = await api.get<MiAporte[]>('/mis-aportes').catch(() => [])
})
</script>

<template>
  <div class="formulario">
    <p v-if="!lista" class="mensaje">Cargando…</p>
    <p v-else-if="!lista.length" class="mensaje">
      Todavía no avisaste aportes. Mirá las <NuxtLink to="/campanas">campañas activas</NuxtLink>.
    </p>
    <div v-for="a in lista ?? []" :key="a.id" class="tarjeta aporte">
      <span>
        <NuxtLink :to="`/campanas/${a.campana?.id}`"><strong>{{ a.campana?.titulo }}</strong></NuxtLink>
        <small>
          {{ a.campana?.organiza?.nombre }} · {{ fechaCorta(a.creado_en) }} ·
          {{ a.tipo === 'dinero' ? formatoPrecio(a.monto) : a.tipo === 'insumos' ? 'Insumos' : 'Voluntariado' }}
        </small>
      </span>
      <span class="etiqueta" :data-estado="a.estado === 'recibido' ? 'aprobado' : a.estado === 'avisado' ? 'pendiente' : 'rechazado'">
        {{ ESTADOS_APORTE[a.estado] }}
      </span>
    </div>
  </div>
</template>

<style scoped>
.aporte {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  align-items: center;
}
.aporte a,
.mensaje a {
  color: var(--accion);
}
.aporte small {
  display: block;
  color: var(--texto-suave);
}
</style>
