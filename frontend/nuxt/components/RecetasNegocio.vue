<script setup lang="ts">
interface Pedido {
  id: string
  estado: string
  mensaje: string | null
  respuesta: string | null
  respondido_en: string | null
  creado_en: string
  mascota_id: string
  receta: { medicamento: string; presentacion: string | null; dosis: string | null; frecuencia: string | null; duracion_dias: number | null; atencion: { fecha: string } | null } | null
  mascota: { nombre: string; especie: string } | null
  usuario: { nombre: string | null; email: string | null; telefono: string | null } | null
}
const props = defineProps<{ prestadorId: string; puedeResponder: boolean }>()
const emit = defineEmits<{ pendientes: [n: number] }>()
const api = useApi()
const vista = ref<'pendiente' | 'respondidos'>('pendiente')
const lista = ref<Pedido[] | null>(null)
const error = ref('')
const respuestas = reactive<Record<string, string>>({})

async function cargar() {
  lista.value = null
  try {
    lista.value = await api.get<Pedido[]>(`/prestadores/${props.prestadorId}/reposiciones?estado=${vista.value}`)
    if (vista.value === 'pendiente') emit('pendientes', lista.value.length)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudieron cargar'
  }
}

async function responder(p: Pedido, estado: 'aprobado' | 'rechazado') {
  error.value = ''
  try {
    await api.post(`/prestadores/${props.prestadorId}/reposiciones/${p.id}`, { estado, respuesta: respuestas[p.id]?.trim() || null })
    await cargar()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo responder'
  }
}

watch(vista, cargar)
onMounted(cargar)
</script>

<template>
  <section class="formulario">
    <div class="vistas">
      <button :class="{ activa: vista === 'pendiente' }" type="button" @click="vista = 'pendiente'">Pendientes</button>
      <button :class="{ activa: vista === 'respondidos' }" type="button" @click="vista = 'respondidos'">Respondidos</button>
    </div>
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-if="!lista" class="mensaje">Cargando…</p>
    <p v-else-if="!lista.length" class="mensaje">
      {{ vista === 'pendiente' ? 'No hay pedidos de reposición pendientes.' : 'Todavía no respondiste pedidos.' }}
    </p>
    <article v-for="p in lista ?? []" :key="p.id" class="tarjeta pedido">
      <header>
        <strong>℞ {{ p.receta?.medicamento }}</strong>
        <small>{{ fechaHora(p.creado_en) }}</small>
      </header>
      <p class="detalle">
        {{ [p.receta?.presentacion, p.receta?.dosis, p.receta?.frecuencia].filter(Boolean).join(' · ') }}
        <span v-if="p.receta?.atencion">· recetado el {{ fechaCorta(p.receta.atencion.fecha) }}</span>
      </p>
      <p>
        Para <NuxtLink :to="`/paciente/${prestadorId}/${p.mascota_id}`">{{ p.mascota?.nombre }}</NuxtLink>, lo pide
        {{ p.usuario?.nombre || p.usuario?.email }}{{ p.usuario?.telefono ? ` · ${p.usuario.telefono}` : '' }}
      </p>
      <p v-if="p.mensaje" class="mensaje-tutor">"{{ p.mensaje }}"</p>
      <template v-if="p.estado === 'pendiente'">
        <template v-if="puedeResponder">
          <input v-model="respuestas[p.id]" maxlength="500" placeholder="Mensaje para el tutor (opcional): pasá a retirar, necesita control…" aria-label="Respuesta" />
          <div class="acciones">
            <button class="boton" type="button" @click="responder(p, 'aprobado')">Aprobar</button>
            <button class="boton secundario" type="button" @click="responder(p, 'rechazado')">Rechazar</button>
          </div>
        </template>
        <small v-else class="nota">Lo responde un profesional o el titular.</small>
      </template>
      <p v-else class="estado" :data-estado="p.estado">
        {{ p.estado === 'aprobado' ? 'Aprobado' : 'Rechazado' }}{{ p.respuesta ? `: ${p.respuesta}` : '' }}
      </p>
    </article>
  </section>
</template>

<style scoped>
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
.pedido {
  display: grid;
  gap: 0.35rem;
}
.pedido header {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
}
.pedido p {
  margin: 0;
  font-size: 0.95rem;
}
.pedido small,
.detalle,
.nota {
  color: var(--texto-suave);
}
.mensaje-tutor {
  font-style: italic;
}
.pedido input {
  font: inherit;
  padding: 0.45rem;
  border: 1px solid var(--borde);
  border-radius: var(--radio-control);
  background: var(--superficie);
  color: var(--texto);
}
.acciones {
  display: flex;
  gap: 0.75rem;
}
.estado[data-estado='aprobado'] {
  color: var(--accion);
  font-weight: 600;
}
.estado[data-estado='rechazado'] {
  color: var(--peligro);
}
</style>
