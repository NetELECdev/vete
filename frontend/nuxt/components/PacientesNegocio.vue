<script setup lang="ts">
const props = defineProps<{ prestadorId: string }>()
const emit = defineEmits<{ darTurno: [mascotaId: string] }>()
const api = useApi()
const lista = ref<Paciente[]>([])
const q = ref('')
const cargando = ref(false)
const error = ref('')
const editando = ref<Paciente | 'nuevo' | null>(null)
const guardando = ref(false)
const errorForm = ref('')
const base = computed(() => `/prestadores/${props.prestadorId}/pacientes`)

const filtrados = computed(() => {
  const t = q.value.trim().toLowerCase()
  if (!t) return lista.value
  return lista.value.filter(
    (p) =>
      p.mascota.nombre.toLowerCase().includes(t) ||
      (p.tutor.nombre ?? '').toLowerCase().includes(t) ||
      (p.mascota.microchip ?? '').includes(t) ||
      (p.tutor.telefono ?? '').includes(t),
  )
})

async function cargar() {
  cargando.value = true
  try {
    lista.value = await api.get<Paciente[]>(base.value)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudieron cargar los pacientes'
  } finally {
    cargando.value = false
  }
}

async function guardar(cuerpo: Record<string, unknown>) {
  guardando.value = true
  errorForm.value = ''
  try {
    if (editando.value === 'nuevo') {
      await api.post(base.value, cuerpo)
    } else if (editando.value) {
      await api.put(`${base.value}/${editando.value.mascota.id}`, cuerpo)
    }
    editando.value = null
    await cargar()
  } catch (e) {
    errorForm.value = e instanceof Error ? e.message : 'No se pudo guardar'
  } finally {
    guardando.value = false
  }
}

const invitacion = ref<{ mascotaId: string; link: string; mensaje: string; email: boolean; telefono: string | null } | null>(null)
const invitando = ref('')
const copiado = ref(false)

async function invitar(p: Paciente) {
  invitando.value = p.mascota.id
  error.value = ''
  copiado.value = false
  try {
    const r = await api.post<{ link: string; mensaje: string; email_enviado: boolean }>(`${base.value}/${p.mascota.id}/invitar-tutor`)
    invitacion.value = { mascotaId: p.mascota.id, link: r.link, mensaje: r.mensaje, email: r.email_enviado, telefono: p.tutor.telefono }
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo generar la invitación'
  } finally {
    invitando.value = ''
  }
}

async function copiar() {
  if (!invitacion.value) return
  await navigator.clipboard.writeText(invitacion.value.link).catch(() => {})
  copiado.value = true
}

const linkWhatsapp = computed(() => {
  const i = invitacion.value
  if (!i) return ''
  const numero = (i.telefono ?? '').replace(/\D/g, '')
  return `https://wa.me/${numero}?text=${encodeURIComponent(i.mensaje)}`
})

onMounted(cargar)
defineExpose({ cargar })
</script>

<template>
  <section class="formulario">
    <PacienteForm
      v-if="editando"
      :key="editando === 'nuevo' ? 'nuevo' : editando.mascota.id"
      :inicial="editando === 'nuevo' ? null : editando"
      :guardando="guardando"
      :error="errorForm"
      @guardar="guardar"
      @cancelar="editando = null"
    />
    <template v-else>
      <div class="barra">
        <input v-model="q" type="search" placeholder="Buscar por mascota, tutor, celular o microchip" />
        <button class="boton" type="button" @click="editando = 'nuevo'">Nuevo paciente</button>
      </div>
      <p v-if="error" class="mensaje error">{{ error }}</p>
      <p v-if="cargando" class="mensaje">Cargando…</p>
      <p v-else-if="!filtrados.length" class="mensaje">
        {{ lista.length ? 'No hay pacientes con esa búsqueda.' : 'Todavía no cargaste pacientes.' }}
      </p>
      <article v-for="p in filtrados" :key="p.paciente_id" class="tarjeta paciente">
        <div>
          <strong>{{ p.mascota.nombre }}</strong>
          <small>
            {{ ESPECIES[p.mascota.especie] }}{{ p.mascota.raza ? ` · ${p.mascota.raza}` : '' }}{{
              p.mascota.fecha_nacimiento ? ` · ${edad(p.mascota.fecha_nacimiento)}` : ''
            }}
          </small>
          <small>
            Tutor: {{ p.tutor.nombre ?? '—' }}{{ p.tutor.telefono ? ` · ${p.tutor.telefono}` : '' }}
            <span v-if="p.tutor.whatsapp_acepta" class="wa">WhatsApp</span>
          </small>
        </div>
        <div class="acciones">
          <NuxtLink class="boton secundario" :to="`/paciente/${prestadorId}/${p.mascota.id}`">Historia</NuxtLink>
          <button class="enlace" type="button" @click="emit('darTurno', p.mascota.id)">Dar turno</button>
          <button class="enlace" type="button" @click="editando = p">Editar</button>
          <button
            v-if="!p.tutor.tiene_cuenta"
            class="enlace"
            type="button"
            :disabled="invitando === p.mascota.id"
            @click="invitar(p)"
          >
            Invitar al tutor
          </button>
          <span v-else class="con-cuenta">Tutor en Vete</span>
        </div>
        <div v-if="invitacion?.mascotaId === p.mascota.id" class="invitacion">
          <p>
            {{ invitacion.email ? 'Le mandamos un email con el link. ' : '' }}También podés mandárselo vos.
            El link vale 14 días.
          </p>
          <div class="acciones">
            <a v-if="invitacion.telefono" class="boton" :href="linkWhatsapp" target="_blank" rel="noopener noreferrer">
              Enviar por WhatsApp
            </a>
            <button class="boton secundario" type="button" @click="copiar">{{ copiado ? 'Copiado' : 'Copiar link' }}</button>
            <button class="enlace" type="button" @click="invitacion = null">cerrar</button>
          </div>
        </div>
      </article>
    </template>
  </section>
</template>

<style scoped>
.invitacion {
  flex-basis: 100%;
  display: grid;
  gap: 0.5rem;
  padding: 0.75rem;
  border-radius: var(--radio-control);
  background: var(--chip-ok-bg);
  color: var(--chip-ok-texto);
  font-size: 0.9rem;
}
.invitacion p {
  margin: 0;
}
.con-cuenta {
  font-size: 0.8rem;
  color: var(--texto-suave);
}
.barra {
  display: flex;
  gap: 0.5rem;
}
.barra input {
  flex: 1;
  font: inherit;
  padding: 0.6rem 0.7rem;
  border: 1px solid var(--borde);
  border-radius: var(--radio-control);
  background: var(--superficie);
  color: var(--texto);
}
.paciente {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
}
.paciente small {
  display: block;
  color: var(--texto-suave);
  margin-top: 0.15rem;
}
.wa {
  margin-left: 0.3rem;
  font-size: 0.7rem;
  padding: 0.05rem 0.4rem;
  border-radius: 999px;
  background: var(--acento-suave);
  color: var(--accion);
}
.acciones {
  display: grid;
  gap: 0.3rem;
  justify-items: end;
}
</style>
