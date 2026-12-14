<script setup lang="ts">
const { modo, elegir } = useTema()
</script>

<template>
  <div class="selector-tema" role="radiogroup" aria-label="Modo de color">
    <button
      v-for="o in OPCIONES_TEMA"
      :key="o.valor"
      type="button"
      role="radio"
      :aria-checked="modo === o.valor"
      :class="{ activa: modo === o.valor }"
      @click="elegir(o.valor)"
    >
      <span aria-hidden="true">{{ o.icono }}</span>
      {{ o.texto }}
    </button>
  </div>
</template>

<style scoped>
.selector-tema {
  display: grid;
  gap: 0.4rem;
}
button {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  padding: 0.65rem 0.85rem;
  font: inherit;
  text-align: left;
  color: var(--texto);
  background: var(--superficie);
  border: 1px solid var(--borde-control);
  border-radius: var(--radio-control);
  cursor: pointer;
}
button.activa {
  border: 2px solid var(--marca);
  font-weight: 700;
}
</style>
