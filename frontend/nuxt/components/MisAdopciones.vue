<script setup lang="ts">
interface MiSolicitud {
  id: string
  estado: string
  respuesta: string | null
  creado_en: string
  adopcion: (Pick<Adopcion, 'id' | 'nombre' | 'especie' | 'fotos' | 'estado'> & {
    mascota_id: string | null
    refugio: { id: string; nombre: string; telefono: string | null } | null
  }) | null
}
const api = useApi()
const lista = ref<MiSolicitud[] | null>(null)
const emit = defineEmits<{ vacio: [boolean] }>()
watch(lista, (v) => v && emit('vacio', !v.length))
const error = ref('')
const cancelando = ref<string | null>(null)

async function cargar() {
  lista.value = await api.get<MiSolicitud[]>('/mis-solicitudes-adopcion').catch((e) => {
    error.value = e instanceof Error ? e.message : 'No se pudieron cargar'
    return []
  })
}

async function cancelar(s: MiSolicitud) {
  error.value = ''
  try {
    await api.post(`/mis-solicitudes-adopcion/${s.id}/cancelar`)
    cancelando.value = null
    await cargar()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cancelar'
  }
}

onMounted(cargar)
</script>

<template>
  <div class="formulario">
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-if="!lista" class="mensaje">Cargando…</p>
    <p v-else-if="!lista.length" class="mensaje">
      No mandaste solicitudes de adopción. Mirá las mascotas que buscan familia en <NuxtLink to="/adopciones">Adoptar</NuxtLink>.
    </p>
    <article v-for="s in lista ?? []" :key="s.id" class="tarjeta solicitud">
      <img v-if="s.adopcion?.fotos[0]" :src="s.adopcion.fotos[0]" alt="" />
      <span v-else class="sin-foto" aria-hidden="true"><Icono :nombre="ICONO_ESPECIE[s.adopcion?.especie ?? ''] ?? 'paw'" /></span>
      <div class="texto">
        <header>
          <NuxtLink :to="`/adopciones/${s.adopcion?.id}`"><strong>{{ s.adopcion?.nombre }}</strong></NuxtLink>
          <span class="etiqueta" :data-estado="estadoSolicitudEtiqueta(s.estado)">{{ ESTADOS_SOLICITUD[s.estado] ?? s.estado }}</span>
        </header>
        <small>{{ s.adopcion?.refugio?.nombre }} · enviada el {{ fechaCorta(s.creado_en) }}</small>
        <small v-if="s.estado === 'en_charla'">
          El refugio se va a comunicar con vos.<template v-if="s.adopcion?.refugio?.telefono"> Su teléfono: {{ s.adopcion.refugio.telefono }}</template>
        </small>
        <small v-if="s.respuesta">Mensaje del refugio: "{{ s.respuesta }}"</small>
        <NuxtLink v-if="s.adopcion?.mascota_id" class="ver" :to="`/mascota/${s.adopcion.mascota_id}`">Ver su ficha en Mis mascotas</NuxtLink>
        <template v-if="['enviada', 'en_charla'].includes(s.estado)">
          <button v-if="cancelando !== s.id" class="enlace cancelar" type="button" @click="cancelando = s.id">Cancelar solicitud</button>
          <span v-else class="cancelar">¿Seguro? <button class="enlace" type="button" @click="cancelar(s)">Sí, cancelar</button></span>
        </template>
      </div>
    </article>
  </div>
</template>

<style scoped>
.solicitud {
  display: grid;
  grid-template-columns: 56px 1fr;
  gap: 0.75rem;
  align-items: start;
}
.solicitud img,
.sin-foto {
  width: 56px;
  height: 56px;
  object-fit: cover;
  border-radius: var(--radio-control);
  background: var(--acento-suave);
}
.sin-foto {
  display: grid;
  place-items: center;
  font-size: 1.8rem;
}
.texto {
  display: grid;
  gap: 0.25rem;
}
.texto header {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
}
.texto a {
  color: var(--accion);
}
.texto small {
  color: var(--texto-suave);
}
.ver {
  font-size: 0.9rem;
}
.cancelar,
.cancelar .enlace {
  justify-self: start;
  color: var(--peligro);
  font-size: 0.9rem;
}
</style>
