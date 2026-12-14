<script setup lang="ts">
useHead({ title: 'Carnet sanitario · Vete', meta: [{ name: 'robots', content: 'noindex' }, { name: 'referrer', content: 'no-referrer' }] })

const route = useRoute()
const api = useApi()
const token = String(route.params.token)
const carnet = ref<Carnet | null>(null)
const error = ref('')

function imprimir() {
  window.print()
}

onMounted(async () => {
  try {
    carnet.value = await api.get<Carnet>(`/publico/carnet/${encodeURIComponent(token)}`)
    useHead({ title: `Carnet de ${carnet.value.mascota.nombre} · Vete` })
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
  }
})
</script>

<template>
  <main class="pagina">
    <p v-if="error" class="tarjeta">{{ error }}</p>
    <p v-else-if="!carnet" class="mensaje">Cargando…</p>
    <template v-else>
      <div class="arriba">
        <small v-if="carnet.vence_en">Este link vence el {{ fechaCorta(carnet.vence_en) }}.</small>
        <button class="boton secundario" type="button" @click="imprimir"><Icono nombre="printer" /> Imprimir o PDF</button>
      </div>
      <CarnetVista :carnet="carnet" />
      <p class="mensaje nota">
        ¿Tenés mascotas? En <NuxtLink to="/">Vete</NuxtLink> podés llevar su carnet, pedir turnos y recibir recordatorios de vacunas.
      </p>
    </template>
  </main>
</template>

<style scoped>
.arriba {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  margin-bottom: 0.75rem;
}
.arriba small,
.nota {
  color: var(--texto-suave);
}
.nota {
  margin-top: 1rem;
}
.nota a {
  color: var(--accion);
}
</style>
