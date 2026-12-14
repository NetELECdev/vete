<script setup lang="ts">
interface Estadia {
  id: string
  mascota_id: string
  desde: string
  hasta: string
  unidades: number
  precio_total: number | null
  estado: string
  notas: string | null
  respuesta: string | null
  cancelada_por: string | null
  servicio: { nombre: string; unidad_precio: string } | null
  mascota: { nombre: string; especie: string; raza: string | null } | null
  tutor: { nombre: string | null; email: string | null; telefono: string | null } | null
}

const props = defineProps<{ prestadorId: string; puedeGestionar: boolean }>()
const emit = defineEmits<{ pendientes: [n: number] }>()
const api = useApi()
const vista = ref<'activas' | 'historial'>('activas')
const lista = ref<Estadia[] | null>(null)
const error = ref('')
const respuestas = reactive<Record<string, string>>({})
const ocupado = ref<string | null>(null)
const hoy = fechaLocal(new Date())
const noLeidos = ref<Record<string, number>>({})

const pedidas = computed(() => (lista.value ?? []).filter((e) => e.estado === 'pedida'))
const enCurso = computed(() => (lista.value ?? []).filter((e) => e.estado === 'confirmada' && e.desde <= hoy))
const proximas = computed(() => (lista.value ?? []).filter((e) => e.estado === 'confirmada' && e.desde > hoy))

async function cargar() {
  lista.value = null
  error.value = ''
  noLeidos.value = await api.get<Record<string, number>>(`/prestadores/${props.prestadorId}/chats/no-leidos`).catch(() => ({}))
  try {
    lista.value = await api.get<Estadia[]>(`/prestadores/${props.prestadorId}/estadias?vista=${vista.value}`)
    if (vista.value === 'activas') emit('pendientes', pedidas.value.length)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudieron cargar'
  }
}

async function responder(e: Estadia, estado: string) {
  ocupado.value = e.id
  error.value = ''
  try {
    await api.post(`/prestadores/${props.prestadorId}/estadias/${e.id}`, { estado, respuesta: respuestas[e.id]?.trim() || null })
    await cargar()
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'No se pudo responder'
  } finally {
    ocupado.value = null
  }
}

const unidadTexto = (e: Estadia) =>
  `${e.unidades} ${e.servicio?.unidad_precio === 'noche' ? (e.unidades === 1 ? 'noche' : 'noches') : e.unidades === 1 ? 'día' : 'días'}`

watch(vista, cargar)
onMounted(cargar)
</script>

<template>
  <section class="formulario">
    <TutoresParaCalificar :prestador-id="prestadorId" />
    <div class="vistas">
      <button :class="{ activa: vista === 'activas' }" type="button" @click="vista = 'activas'">Activas</button>
      <button :class="{ activa: vista === 'historial' }" type="button" @click="vista = 'historial'">Historial</button>
    </div>
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-if="!lista" class="mensaje">Cargando…</p>
    <p v-else-if="!lista.length" class="mensaje">
      {{ vista === 'activas' ? 'No hay pedidos ni estadías en curso.' : 'Todavía no hay estadías terminadas, rechazadas ni canceladas.' }}
    </p>

    <template v-for="grupo in vista === 'activas'
      ? [{ titulo: 'Para responder', items: pedidas }, { titulo: 'En curso', items: enCurso }, { titulo: 'Próximas', items: proximas }]
      : [{ titulo: '', items: lista ?? [] }]" :key="grupo.titulo">
      <h3 v-if="grupo.titulo && grupo.items.length">{{ grupo.titulo }}</h3>
      <article v-for="e in grupo.items" :key="e.id" class="tarjeta estadia" :class="{ nueva: e.estado === 'pedida' }">
        <header>
          <span>
            <strong>
              {{ e.mascota?.nombre }} · {{ e.servicio?.nombre }}
            </strong>
            <small>
              {{ ESPECIES[e.mascota?.especie ?? ''] ?? e.mascota?.especie }}{{ e.mascota?.raza ? `, ${e.mascota.raza}` : '' }} ·
              {{ fechaCorta(e.desde) }} al {{ fechaCorta(e.hasta) }} · {{ unidadTexto(e) }}
              <template v-if="e.precio_total !== null"> · {{ formatoPrecio(e.precio_total) }}</template>
            </small>
          </span>
          <span
            class="etiqueta"
            :data-estado="['rechazada', 'cancelada'].includes(e.estado) ? 'rechazado' : e.estado === 'pedida' ? 'pendiente' : 'aprobado'"
          >
            {{ ESTADOS_ESTADIA[e.estado] ?? e.estado }}
          </span>
        </header>
        <small>
          Tutor: {{ e.tutor?.nombre || e.tutor?.email }}{{ e.tutor?.telefono ? ` · ${e.tutor.telefono}` : '' }}
        </small>
        <NuxtLink v-if="['pedida', 'confirmada', 'finalizada'].includes(e.estado)" class="chat" :to="`/chat/estadia/${e.id}`">
          <Icono nombre="message-circle" /> Mensajes<template v-if="noLeidos[`estadia:${e.id}`]"> ({{ noLeidos[`estadia:${e.id}`] }} sin leer)</template>
        </NuxtLink>
        <p v-if="e.notas" class="notas">"{{ e.notas }}"</p>
        <small v-if="e.respuesta" class="nota">Respuesta: {{ e.respuesta }}</small>
        <span v-if="e.estado === 'finalizada'" class="calificacion">
          <CalificarTutor :prestador-id="prestadorId" tipo="estadia" :ref-id="e.id" />
        </span>
        <template v-if="puedeGestionar && ['pedida', 'confirmada'].includes(e.estado)">
          <input v-model="respuestas[e.id]" maxlength="500" placeholder="Mensaje para el tutor (opcional)" aria-label="Mensaje" />
          <div class="acciones">
            <template v-if="e.estado === 'pedida'">
              <button class="boton" type="button" :disabled="ocupado === e.id" @click="responder(e, 'confirmada')">Confirmar</button>
              <button class="boton secundario" type="button" :disabled="ocupado === e.id" @click="responder(e, 'rechazada')">Rechazar</button>
            </template>
            <template v-else>
              <button v-if="e.desde <= hoy" class="boton" type="button" :disabled="ocupado === e.id" @click="responder(e, 'finalizada')">
                Terminó
              </button>
              <button class="enlace cancelar" type="button" :disabled="ocupado === e.id" @click="responder(e, 'cancelada')">Cancelar</button>
            </template>
          </div>
        </template>
      </article>
    </template>
  </section>
</template>

<style scoped>
.calificacion {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}
h3 {
  font-size: 0.95rem;
  color: var(--accion);
  margin: 0.5rem 0 0;
}
.vistas {
  display: inline-flex;
  border: 1px solid var(--borde);
  border-radius: 999px;
  overflow: hidden;
  align-self: start;
}
.vistas button {
  font: inherit;
  border: none;
  background: var(--superficie);
  color: var(--texto-suave);
  padding: 0.3rem 0.9rem;
  cursor: pointer;
}
.vistas button.activa {
  background: var(--accion);
  color: var(--bg);
  font-weight: 600;
}
.estadia {
  display: grid;
  gap: 0.35rem;
}
.estadia.nueva {
  border-left: 4px solid var(--destacado);
}
.estadia header {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  align-items: start;
}
.estadia header small {
  display: block;
  color: var(--texto-suave);
}
.estadia a {
  color: var(--accion);
}
.chat {
  justify-self: start;
  font-size: 0.9rem;
}
.notas {
  margin: 0;
  font-style: italic;
  font-size: 0.9rem;
}
.nota {
  color: var(--texto-suave);
}
.estadia input {
  font: inherit;
  padding: 0.4rem 0.6rem;
  border: 1px solid var(--borde);
  border-radius: var(--radio-control);
  background: var(--superficie);
  color: var(--texto);
}
.acciones {
  display: flex;
  gap: 0.75rem;
  align-items: center;
}
.cancelar {
  color: var(--peligro);
}
</style>
