<script setup lang="ts">
const props = defineProps<{ puntos: { valor: number; medido_en: string }[] }>()
const W = 320
const H = 120
const P = 24
const datos = computed(() => props.puntos.map((p) => ({ x: new Date(p.medido_en).getTime(), y: Number(p.valor) })))
const escala = computed(() => {
  const xs = datos.value.map((d) => d.x)
  const ys = datos.value.map((d) => d.y)
  const minY = Math.min(...ys)
  const maxY = Math.max(...ys)
  const margen = Math.max((maxY - minY) * 0.15, 0.5)
  return { minX: Math.min(...xs), maxX: Math.max(...xs), minY: minY - margen, maxY: maxY + margen }
})
const px = (x: number) => {
  const { minX, maxX } = escala.value
  return maxX === minX ? W / 2 : P + ((x - minX) / (maxX - minX)) * (W - 2 * P)
}
const py = (y: number) => {
  const { minY, maxY } = escala.value
  return H - P / 2 - ((y - minY) / (maxY - minY)) * (H - P)
}
const linea = computed(() => datos.value.map((d, i) => `${i ? 'L' : 'M'}${px(d.x).toFixed(1)},${py(d.y).toFixed(1)}`).join(' '))
const ultimo = computed(() => datos.value[datos.value.length - 1])
</script>

<template>
  <figure class="grafico">
    <svg :viewBox="`0 0 ${W} ${H}`" role="img" :aria-label="`Peso: último ${ultimo?.y} kg`">
      <path :d="linea" fill="none" stroke="var(--acento)" stroke-width="2.5" stroke-linejoin="round" />
      <g v-for="(d, i) in datos" :key="i">
        <circle :cx="px(d.x)" :cy="py(d.y)" r="4" fill="var(--accion)">
          <title>{{ new Date(d.x).toLocaleDateString('es-AR') }}: {{ d.y }} kg</title>
        </circle>
      </g>
      <text v-if="ultimo" :x="px(ultimo.x)" :y="py(ultimo.y) - 9" text-anchor="end" font-size="12" fill="var(--texto)">
        {{ ultimo.y.toString().replace('.', ',') }} kg
      </text>
    </svg>
  </figure>
</template>

<style scoped>
.grafico {
  margin: 0;
}
svg {
  width: 100%;
  height: auto;
  display: block;
}
</style>
