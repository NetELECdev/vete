<script setup lang="ts">
import 'leaflet/dist/leaflet.css'
import type { Map as MapaLeaflet, LayerGroup } from 'leaflet'

const props = defineProps<{ items: Lugar[]; centro?: { lat: number; lng: number } | null; alto?: string }>()
const contenedor = ref<HTMLDivElement | null>(null)
let mapa: MapaLeaflet | null = null
let capa: LayerGroup | null = null
let L: typeof import('leaflet') | null = null

function esc(t: string) {
  return t.replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]!)
}

function pintar() {
  if (!mapa || !L || !capa) return
  capa.clearLayers()
  const puntos: [number, number][] = []
  for (const l of props.items) {
    if (l.lat == null || l.lng == null) continue
    const p: [number, number] = [l.lat, l.lng]
    puntos.push(p)
    const icono = L.divIcon({ html: `<span>${svgIcono(ICONO_LUGAR[l.categoria] ?? 'map-pin', 18)}</span>`, className: 'pin-lugar', iconSize: [32, 32], iconAnchor: [16, 16] })
    L.marker(p, { icon: icono, title: l.nombre })
      .bindPopup(
        `<strong>${esc(l.nombre)}</strong><br><small>${esc(CATEGORIAS_LUGAR[l.categoria] ?? '')}</small>` +
          (props.items.length > 1 ? `<br><a href="/lugares/${encodeURIComponent(l.id)}">Ver lugar</a>` : ''),
      )
      .addTo(capa)
  }
  if (props.centro) {
    L.circleMarker([props.centro.lat, props.centro.lng], { radius: 6, color: '#fff', weight: 2, fillColor: '#2563eb', fillOpacity: 1 })
      .bindTooltip('Vos')
      .addTo(capa)
    puntos.push([props.centro.lat, props.centro.lng])
  }
  if (puntos.length === 1) mapa.setView(puntos[0]!, 16)
  else if (puntos.length > 1) mapa.fitBounds(L.latLngBounds(puntos), { padding: [30, 30], maxZoom: 15 })
}

onMounted(async () => {
  L = await import('leaflet')
  if (!contenedor.value) return
  mapa = L.map(contenedor.value, { scrollWheelZoom: false }).setView([-34.6, -64.5], 4)
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
  }).addTo(mapa)
  capa = L.layerGroup().addTo(mapa)
  pintar()
})

watch(() => [props.items, props.centro], pintar, { deep: true })

onBeforeUnmount(() => {
  mapa?.remove()
  mapa = null
})
</script>

<template>
  <div ref="contenedor" class="mapa" :style="{ height: alto ?? 'min(60vh, 460px)' }" role="region" aria-label="Mapa de lugares pet friendly" />
</template>

<style scoped>
.mapa {
  border-radius: var(--radio);
  border: 1px solid var(--borde);
  z-index: 0;
}
:global(.pin-lugar) {
  display: grid;
  place-items: center;
  background: #fff;
  border: 2px solid #274e13;
  border-radius: 50%;
  color: #274e13;
  box-shadow: 0 1px 4px rgb(0 0 0 / 0.3);
}
:global(.pin-lugar span) {
  display: flex;
}
</style>
