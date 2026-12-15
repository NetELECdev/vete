<script setup lang="ts">
interface MiLugar {
  id: string
  nombre: string
  categoria: string
  localidad: string
  estado: string
  motivo: string | null
  creado_en: string
}
const ESTADOS: Record<string, [string, string]> = {
  pendiente: ['En revisión', 'pendiente'],
  aprobado: ['Publicado', 'aprobado'],
  rechazado: ['No publicado', 'rechazado'],
  oculto: ['Oculto', 'rechazado'],
}
const api = useApi()
const lista = ref<MiLugar[] | null>(null)
const emit = defineEmits<{ vacio: [boolean] }>()
watch(lista, (v) => v && emit('vacio', !v.length))

onMounted(async () => {
  lista.value = await api.get<MiLugar[]>('/mis-lugares').catch(() => [])
})
</script>

<template>
  <div class="formulario">
    <p v-if="!lista" class="mensaje">Cargando…</p>
    <p v-else-if="!lista.length" class="mensaje">
      ¿Conocés un bar, una plaza o un hotel que acepte mascotas? <NuxtLink to="/lugares/proponer">Sumalo</NuxtLink>.
    </p>
    <div v-for="l in lista ?? []" :key="l.id" class="tarjeta lugar">
      <span>
        <NuxtLink v-if="l.estado === 'aprobado'" :to="`/lugares/${l.id}`"><strong><Icono :nombre="ICONO_LUGAR[l.categoria]" /> {{ l.nombre }}</strong></NuxtLink>
        <strong v-else><Icono :nombre="ICONO_LUGAR[l.categoria]" /> {{ l.nombre }}</strong>
        <small>{{ l.localidad }} · {{ fechaCorta(l.creado_en) }}{{ l.motivo ? ` · ${l.motivo}` : '' }}</small>
      </span>
      <span class="etiqueta" :data-estado="ESTADOS[l.estado]?.[1]">{{ ESTADOS[l.estado]?.[0] }}</span>
    </div>
  </div>
</template>

<style scoped>
.lugar {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  align-items: center;
}
.lugar a,
.mensaje a {
  color: var(--accion);
}
.lugar small {
  display: block;
  color: var(--texto-suave);
}
</style>
