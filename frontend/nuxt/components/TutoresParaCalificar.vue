<script setup lang="ts">
const props = defineProps<{ prestadorId: string }>()

interface Pendiente {
  tipo: 'turno' | 'estadia'
  id: string
  fecha: string
  estado: string
  mascota: string | null
  servicio: string | null
  tutor: string | null
}
const api = useApi()
const lista = ref<Pendiente[]>([])
const abierto = ref(false)

async function cargar() {
  lista.value = await api.get<Pendiente[]>(`/prestadores/${props.prestadorId}/calificaciones/pendientes`).catch(() => [])
}

function hecha(p: Pendiente) {
  lista.value = lista.value.filter((x) => x.id !== p.id)
}

onMounted(cargar)
</script>

<template>
  <div v-if="lista.length" class="tarjeta pendientes">
    <button class="cabecera" type="button" @click="abierto = !abierto">
      <span><Icono nombre="star" /> Tutores para calificar <span class="contador">{{ lista.length }}</span></span>
      <span aria-hidden="true">{{ abierto ? '▲' : '▼' }}</span>
    </button>
    <template v-if="abierto">
      <small class="ayuda">Turnos y estadías de los últimos 60 días que todavía no calificaste. Lo ven el tutor y, si lo autoriza, los refugios.</small>
      <div v-for="p in lista" :key="p.id" class="item">
        <span>
          <strong>{{ p.mascota }}</strong> · {{ p.tutor || 'Tutor' }}
          <small>
            {{ p.tipo === 'turno' ? fechaHora(p.fecha) : `Terminó el ${fechaCorta(p.fecha)}` }} · {{ p.servicio || (p.tipo === 'turno' ? 'Turno' : 'Estadía') }}
            <template v-if="p.estado === 'ausente'"> · no vino</template>
          </small>
        </span>
        <CalificarTutor :prestador-id="prestadorId" :tipo="p.tipo" :ref-id="p.id" @guardada="hecha(p)" />
      </div>
    </template>
  </div>
</template>

<style scoped>
.pendientes {
  display: grid;
  gap: 0.5rem;
}
.cabecera {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border: 0;
  background: none;
  padding: 0;
  font: inherit;
  font-weight: 600;
  color: var(--accion);
  cursor: pointer;
  text-align: left;
}
.contador {
  display: inline-block;
  min-width: 1.4rem;
  padding: 0 0.4rem;
  border-radius: 999px;
  background: var(--destacado);
  color: var(--destacado-texto);
  text-align: center;
  font-size: 0.85rem;
}
.ayuda {
  color: var(--texto-suave);
}
.item {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 0.5rem;
  align-items: center;
  padding-top: 0.5rem;
  border-top: 1px solid var(--borde);
}
.item small {
  display: block;
  color: var(--texto-suave);
}
</style>
