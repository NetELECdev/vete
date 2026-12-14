<script setup lang="ts">
import 'leaflet/dist/leaflet.css'
import type { Map as MapaLeaflet, LayerGroup, LeafletMouseEvent } from 'leaflet'

const props = defineProps<{
  items?: AvisoPerdida[]
  centro?: { lat: number; lng: number } | null
  elegir?: boolean
  punto?: { lat: number; lng: number } | null
  alto?: string
}>()
const emit = defineEmits<{ elegir: [{ lat: number; lng: number }] }>()

const contenedor = ref<HTMLDivElement | null>(null)
let mapa: MapaLeaflet | null = null
let capa: LayerGroup | null = null
let L: typeof import('leaflet') | null = null

const COLORES = { perdida: ['#8a1c1c', '#e35d5d'], encontrada: ['#274E13', '#6AA84F'] } as const

function esc(t: string) {
  return t.replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]!)
}

function pintar(encuadrar = true) {
  if (!mapa || !L || !capa) return
  capa.clearLayers()
  const puntos: [number, number][] = []
  for (const a of props.items ?? []) {
    if (a.lat == null || a.lng == null) continue
    const p: [number, number] = [a.lat, a.lng]
    puntos.push(p)
    const [borde, relleno] = COLORES[a.tipo]
    L.circleMarker(p, { radius: 9, color: borde, weight: 2, fillColor: relleno, fillOpacity: 0.9 })
      .bindPopup(`<strong>${esc(tituloAviso(a))}</strong><br><small>${esc(a.zona)}</small><br><a href="/perdidas/${encodeURIComponent(a.id)}">Ver aviso</a>`)
      .addTo(capa)
  }
  if (props.punto) {
    const p: [number, number] = [props.punto.lat, props.punto.lng]
    L.circle(p, { radius: 150, color: '#274E13', weight: 2, fillColor: '#E9C46A', fillOpacity: 0.4 }).addTo(capa)
    puntos.push(p)
  }
  if (props.centro) {
    L.circleMarker([props.centro.lat, props.centro.lng], { radius: 6, color: '#fff', weight: 2, fillColor: '#2563eb', fillOpacity: 1 })
      .bindTooltip('Vos')
      .addTo(capa)
    puntos.push([props.centro.lat, props.centro.lng])
  }
  if (!encuadrar) return
  if (puntos.length === 1) mapa.setView(puntos[0]!, 15)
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
  if (props.elegir) {
    mapa.on('click', (e: LeafletMouseEvent) => emit('elegir', { lat: e.latlng.lat, lng: e.latlng.lng }))
  }
  pintar()
})

watch(() => [props.items, props.centro], () => pintar(), { deep: true })
watch(() => props.punto, () => pintar(!props.elegir || !mapa?.getZoom() || mapa.getZoom() < 12), { deep: true })

onBeforeUnmount(() => {
  mapa?.remove()
  mapa = null
})
</script>

<template>
  <div ref="contenedor" class="mapa" :class="{ elegir }" :style="{ height: alto ?? 'min(60vh, 460px)' }" role="region" aria-label="Mapa" />
</template>

<style scoped>
.mapa {
  border-radius: var(--radio);
  border: 1px solid var(--borde);
  z-index: 0;
}
.elegir {
  cursor: crosshair;
}
</style>
