<script setup lang="ts">
import 'leaflet/dist/leaflet.css'
import type { Map as MapaLeaflet, LayerGroup } from 'leaflet'

const props = defineProps<{ items: PrestadorPublico[]; centro?: { lat: number; lng: number } | null }>()
const contenedor = ref<HTMLDivElement | null>(null)
let mapa: MapaLeaflet | null = null
let capa: LayerGroup | null = null
let L: typeof import('leaflet') | null = null

const conUbicacion = computed(() => props.items.filter((p) => p.lat != null && p.lng != null))

function esc(t: string) {
  return t.replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]!)
}

function pintar() {
  if (!mapa || !L || !capa) return
  capa.clearLayers()
  const puntos: [number, number][] = []
  for (const p of conUbicacion.value) {
    const punto: [number, number] = [p.lat!, p.lng!]
    puntos.push(punto)
    const nota = p.resenas ? `<br>★ ${String(p.resenas.promedio).replace('.', ',')} (${p.resenas.cantidad})` : ''
    L.circleMarker(punto, { radius: 9, color: '#274E13', weight: 2, fillColor: '#6AA84F', fillOpacity: 0.9 })
      .bindPopup(
        `<strong>${esc(p.nombre)}</strong><br><small>${esc(TIPOS_PRESTADOR[p.tipo] ?? p.tipo)}</small>${nota}<br><a href="/p/${encodeURIComponent(p.id)}">Ver ficha</a>`,
      )
      .addTo(capa)
  }
  if (props.centro) {
    L.circleMarker([props.centro.lat, props.centro.lng], { radius: 6, color: '#fff', weight: 2, fillColor: '#2563eb', fillOpacity: 1 })
      .bindTooltip('Vos')
      .addTo(capa)
    puntos.push([props.centro.lat, props.centro.lng])
  }
  if (puntos.length === 1) mapa.setView(puntos[0], 14)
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
  <div class="mapa-envoltorio">
    <div ref="contenedor" class="mapa" role="region" aria-label="Mapa de lugares" />
    <p v-if="items.length && !conUbicacion.length" class="mensaje">Ninguno de estos lugares cargó su ubicación todavía.</p>
    <p v-else-if="items.length > conUbicacion.length" class="mensaje nota">
      {{ items.length - conUbicacion.length }} lugar(es) de la lista no tienen ubicación cargada y no aparecen en el mapa.
    </p>
  </div>
</template>

<style scoped>
.mapa {
  height: min(60vh, 460px);
  border-radius: var(--radio);
  border: 1px solid var(--borde);
  z-index: 0;
}
.nota {
  font-size: 0.85rem;
  color: var(--texto-suave);
}
</style>
