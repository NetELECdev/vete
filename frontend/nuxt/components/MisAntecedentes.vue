<script setup lang="ts">
interface Recibida {
  id: string
  puntaje: number
  comentario: string | null
  creado_en: string
  negocio: { id: string; nombre: string; tipo: string } | null
}
const api = useApi()
const datos = ref<{ resumen: Antecedentes; calificaciones: Recibida[] } | null>(null)
const emit = defineEmits<{ vacio: [boolean] }>()
watch(datos, (v) => v && emit('vacio', !v.calificaciones.length))
const error = ref('')
const verTodas = ref(false)

onMounted(async () => {
  try {
    datos.value = await api.get('/mis-antecedentes')
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudieron cargar'
  }
})
</script>

<template>
  <div class="formulario">
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-else-if="!datos" class="mensaje">Cargando…</p>
    <template v-else>
      <p class="mensaje">
        Esto es lo que ve un refugio si, al pedir una adopción, elegís compartir tus antecedentes. Sin tu permiso no lo ve nadie.
      </p>
      <AntecedentesTutor :a="datos.resumen" />
      <template v-if="datos.calificaciones.length">
        <button class="enlace" type="button" @click="verTodas = !verTodas">
          {{ verTodas ? 'Ocultar' : 'Ver' }} las calificaciones que te dieron ({{ datos.calificaciones.length }})
        </button>
        <ul v-if="verTodas" class="lista">
          <li v-for="c in datos.calificaciones" :key="c.id">
            {{ '★'.repeat(c.puntaje) }} · {{ c.negocio?.nombre }} · {{ fechaCorta(c.creado_en) }}
            <template v-if="c.comentario"> · "{{ c.comentario }}"</template>
          </li>
        </ul>
      </template>
    </template>
  </div>
</template>

<style scoped>
.lista {
  margin: 0;
  padding-left: 1.1rem;
  color: var(--texto-suave);
  font-size: 0.9rem;
}
</style>
