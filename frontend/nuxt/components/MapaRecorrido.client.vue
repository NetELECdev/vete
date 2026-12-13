<script setup lang="ts">
import 'leaflet/dist/leaflet.css'
import type { Map as MapaLeaflet, Polyline, CircleMarker } from 'leaflet'

const props = defineProps<{ puntos: { lat: number; lng: number }[]; seguir?: boolean }>()
const contenedor = ref<HTMLDivElement | null>(null)
let mapa: MapaLeaflet | null = null
let linea: Polyline | null = null
let salida: CircleMarker | null = null
let actual: CircleMarker | null = null
let L: typeof import('leaflet') | null = null
let ajustado = false

function pintar() {
  if (!mapa || !L || !linea || !salida || !actual) return
  const tramo = props.puntos.map((p) => [p.lat, p.lng] as [number, number])
  linea.setLatLngs(tramo)
  if (!tramo.length) return
  salida.setLatLng(tramo[0]!)
  actual.setLatLng(tramo[tramo.length - 1]!)
  if (!ajustado && tramo.length > 1) {
    mapa.fitBounds(L.latLngBounds(tramo), { padding: [30, 30], maxZoom: 17 })
    ajustado = true
  } else if (!ajustado || props.seguir) {
    mapa.setView(tramo[tramo.length - 1]!, Math.max(mapa.getZoom(), 16))
    ajustado = true
  }
}

onMounted(async () => {
  L = await import('leaflet')
  if (!contenedor.value) return
  mapa = L.map(contenedor.value).setView([-34.6, -64.5], 4)
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
  }).addTo(mapa)
  linea = L.polyline([], { color: '#274E13', weight: 5, opacity: 0.85 }).addTo(mapa)
  salida = L.circleMarker([0, 0], { radius: 6, color: '#274E13', weight: 2, fillColor: '#F4F9EF', fillOpacity: 1 })
    .bindTooltip('Salida')
    .addTo(mapa)
  actual = L.circleMarker([0, 0], { radius: 8, color: '#fff', weight: 2, fillColor: '#6AA84F', fillOpacity: 1 })
    .bindTooltip('Ahora')
    .addTo(mapa)
  pintar()
})

watch(() => props.puntos.length, pintar)

onBeforeUnmount(() => {
  mapa?.remove()
  mapa = null
})
</script>

<template>
  <div ref="contenedor" class="mapa" role="img" aria-label="Mapa del recorrido del paseo" />
</template>

<style scoped>
.mapa {
  height: 55dvh;
  min-height: 280px;
  border-radius: var(--radio);
  border: 1px solid var(--borde);
}
</style>
