<script setup lang="ts">
const props = withDefaults(defineProps<{ nombre: string; tam?: number | string; grosor?: number }>(), { tam: '1.2em', grosor: 1.75 })
const cuerpo = computed(() => ICONOS[props.nombre] ?? ICONOS.paw)
</script>

<template>
  <!-- eslint-disable-next-line vue/no-v-html -- contenido fijo de utils/iconos.ts -->
  <svg
    class="icono-svg"
    xmlns="http://www.w3.org/2000/svg"
    :width="tam"
    :height="tam"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    :stroke-width="grosor"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
    focusable="false"
    v-html="cuerpo"
  />
</template>

<style scoped>
.icono-svg {
  flex-shrink: 0;
  vertical-align: -0.2em;
}
</style>
