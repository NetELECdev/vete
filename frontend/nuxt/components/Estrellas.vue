<script setup lang="ts">
const props = defineProps<{ valor: number | null | undefined; editable?: boolean; tamano?: string }>()
const emit = defineEmits<{ 'update:valor': [v: number] }>()
const hover = ref(0)
const mostrado = computed(() => hover.value || props.valor || 0)
</script>

<template>
  <span v-if="editable" class="estrellas editable" role="radiogroup" aria-label="Puntaje" :style="{ fontSize: tamano }" @mouseleave="hover = 0">
    <button
      v-for="n in 5"
      :key="n"
      type="button"
      role="radio"
      :aria-checked="valor === n"
      :aria-label="`${n} de 5`"
      :class="{ llena: n <= mostrado }"
      @mouseenter="hover = n"
      @click="emit('update:valor', n)"
    >
      ★
    </button>
  </span>
  <span v-else class="estrellas" :style="{ fontSize: tamano }" :aria-label="`${valor ?? 0} de 5`">
    <span v-for="n in 5" :key="n" :class="{ llena: n <= Math.round(valor ?? 0) }" aria-hidden="true">★</span>
  </span>
</template>

<style scoped>
.estrellas {
  display: inline-flex;
  gap: 0.05em;
  color: var(--borde);
  line-height: 1;
}
.llena {
  color: var(--dorado);
}
.editable button {
  font: inherit;
  font-size: 1.6em;
  background: none;
  border: none;
  padding: 0 0.05em;
  cursor: pointer;
  color: var(--borde);
}
.editable button.llena {
  color: var(--dorado);
}
</style>
