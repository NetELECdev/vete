<script setup lang="ts">
const props = defineProps<{ a: Antecedentes }>()
const meses = computed(() => {
  if (!props.a.miembro_desde) return ''
  const d = new Date(props.a.miembro_desde)
  const n = (new Date().getFullYear() - d.getFullYear()) * 12 + new Date().getMonth() - d.getMonth()
  return n < 1 ? 'Se sumó a Vete este mes' : n < 12 ? `En Vete hace ${n} mes${n === 1 ? '' : 'es'}` : `En Vete hace ${Math.floor(n / 12)} año${n >= 24 ? 's' : ''}`
})
</script>

<template>
  <div class="antecedentes">
    <p class="linea">
      <span v-if="a.calificaciones">
        <Estrellas :valor="a.promedio" tamano="0.95rem" /> {{ numeroAR(a.promedio) }} ({{ a.calificaciones }} calificaci{{ a.calificaciones === 1 ? 'ón' : 'ones' }} de negocios)
      </span>
      <span v-else>Sin calificaciones de negocios todavía</span>
    </p>
    <ul>
      <li>{{ meses }}</li>
      <li v-if="a.mascotas">
        {{ a.mascotas }} mascota{{ a.mascotas === 1 ? '' : 's' }}:
        {{ [
          a.mascotas_al_dia ? `${a.mascotas_al_dia} con vacunas y desparasitación al día` : '',
          a.mascotas_con_vencidos ? `${a.mascotas_con_vencidos} con alguna dosis vencida` : '',
          a.mascotas_sin_registros ? `${a.mascotas_sin_registros} sin registros en Vete` : '',
        ].filter(Boolean).join(', ') }}
      </li>
      <li v-else>No tiene mascotas cargadas en Vete</li>
      <li>Turnos en los últimos 2 años: {{ a.turnos_atendidos }} atendido{{ a.turnos_atendidos === 1 ? '' : 's' }}, {{ a.turnos_ausentes }} sin aviso</li>
      <li v-if="a.estadias_finalizadas || a.estadias_canceladas">
        Estadías: {{ a.estadias_finalizadas }} terminada{{ a.estadias_finalizadas === 1 ? '' : 's' }}, {{ a.estadias_canceladas }} cancelada{{ a.estadias_canceladas === 1 ? '' : 's' }} por la persona
      </li>
      <li v-if="a.adopciones_previas">Adoptó {{ a.adopciones_previas }} vez{{ a.adopciones_previas === 1 ? '' : 'es' }} por Vete</li>
    </ul>
    <blockquote v-for="(c, i) in a.comentarios" :key="i">
      {{ '★'.repeat(c.puntaje) }} "{{ c.comentario }}" · {{ c.negocio }}, {{ fechaCorta(c.fecha) }}
    </blockquote>
  </div>
</template>

<style scoped>
.antecedentes {
  display: grid;
  gap: 0.3rem;
  padding: 0.6rem;
  border-radius: var(--radio-control);
  background: var(--bg);
  font-size: 0.9rem;
}
.linea {
  margin: 0;
  font-weight: 600;
}
ul {
  margin: 0;
  padding-left: 1.1rem;
  color: var(--texto-suave);
}
blockquote {
  margin: 0;
  color: var(--texto-suave);
  font-style: italic;
}
</style>
