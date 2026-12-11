<script setup lang="ts">
interface Persona {
  id: string
  rol: string
  pendiente: boolean
  nombre: string
  contacto: string | null
  soy_yo: boolean
}
const props = defineProps<{ mascotaId: string; nombreMascota: string; soyTitular: boolean }>()
const emit = defineEmits<{ transferida: [] }>()
const confirmando = ref('')
const api = useApi()
const base = computed(() => `/mis-mascotas/${props.mascotaId}/personas`)
const lista = ref<Persona[] | null>(null)
const error = ref('')
const d = reactive({ nombre: '', email: '', telefono: '', rol: 'familiar' })
const enviando = ref(false)
const invitacion = ref<{ link: string; mensaje: string; email: boolean; telefono: string | null } | null>(null)
const copiado = ref(false)
const ROLES: Record<string, string> = { titular: 'Titular', familiar: 'Familiar', cuidador: 'Cuidador/a' }

async function cargar() {
  try {
    lista.value = await api.get<Persona[]>(base.value)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
  }
}

async function invitar() {
  enviando.value = true
  error.value = ''
  copiado.value = false
  try {
    const r = await api.post<{ link: string; mensaje: string; email_enviado: boolean; telefono: string | null }>(base.value, {
      nombre: d.nombre.trim(),
      email: d.email.trim() || null,
      telefono: normalizarCelular(d.telefono),
      rol: d.rol,
    })
    invitacion.value = { link: r.link, mensaje: r.mensaje, email: r.email_enviado, telefono: r.telefono }
    Object.assign(d, { nombre: '', email: '', telefono: '' })
    await cargar()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo invitar'
  } finally {
    enviando.value = false
  }
}

async function quitar(p: Persona) {
  error.value = ''
  try {
    await api.pedir(`${base.value}/${p.id}`, { method: 'DELETE' })
    if (p.soy_yo) return navigateTo('/inicio', { replace: true })
    await cargar()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo quitar'
  }
}

async function transferir(p: Persona) {
  if (confirmando.value !== p.id) {
    confirmando.value = p.id
    return
  }
  error.value = ''
  try {
    await api.post(`/mis-mascotas/${props.mascotaId}/transferir`, { vinculo_id: p.id })
    confirmando.value = ''
    emit('transferida')
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo transferir'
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
  return `https://wa.me/${(i.telefono ?? '').replace(/\D/g, '')}?text=${encodeURIComponent(i.mensaje)}`
})

onMounted(cargar)
</script>

<template>
  <section class="formulario">
    <p v-if="soyTitular" class="mensaje">
      Para transferir a {{ nombreMascota }} a otro tutor, compartila primero y, cuando acepte, tocá "Hacer titular". Vos
      quedás como familiar y después te podés quitar.
    </p>
    <p class="mensaje">
      Las personas que sumes ven la libreta, el peso, los turnos, las atenciones y los archivos de {{ nombreMascota }}, y pueden
      anotar pesos y vacunas. Solo el titular cambia los datos y la foto.
    </p>
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-if="!lista" class="mensaje">Cargando…</p>
    <ul v-else class="lista">
      <li v-for="p in lista" :key="p.id" class="tarjeta">
        <div>
          <strong>{{ p.nombre }}{{ p.soy_yo ? ' (vos)' : '' }}</strong>
          <small>{{ ROLES[p.rol] ?? p.rol }}{{ p.pendiente ? ' · invitación pendiente' : '' }}{{ p.contacto && !p.soy_yo ? ` · ${p.contacto}` : '' }}</small>
        </div>
        <button
          v-if="soyTitular && p.rol !== 'titular' && !p.pendiente"
          class="enlace"
          type="button"
          @click="transferir(p)"
        >
          {{ confirmando === p.id ? `¿Seguro? ${p.nombre} pasa a ser titular` : 'Hacer titular' }}
        </button>
        <button v-if="p.rol !== 'titular' && (soyTitular || p.soy_yo)" class="enlace" type="button" @click="quitar(p)">
          {{ p.soy_yo ? 'Dejar de verla' : p.pendiente ? 'Cancelar' : 'Quitar' }}
        </button>
      </li>
    </ul>

    <div v-if="invitacion" class="tarjeta formulario invitacion">
      <p>{{ invitacion.email ? 'Le mandamos un email con el link. ' : '' }}También podés mandárselo vos. Vale 14 días.</p>
      <div class="acciones">
        <a v-if="invitacion.telefono" class="boton" :href="linkWhatsapp" target="_blank" rel="noopener noreferrer">Enviar por WhatsApp</a>
        <button class="boton secundario" type="button" @click="copiar">{{ copiado ? 'Copiado' : 'Copiar link' }}</button>
        <button class="enlace" type="button" @click="invitacion = null">cerrar</button>
      </div>
    </div>

    <form v-if="soyTitular" class="tarjeta formulario" @submit.prevent="invitar">
      <h3>Compartir con alguien</h3>
      <div class="fila">
        <label class="campo">
          Nombre
          <input v-model="d.nombre" required minlength="2" maxlength="80" />
        </label>
        <label class="campo">
          Es…
          <select v-model="d.rol">
            <option value="familiar">Familiar</option>
            <option value="cuidador">Cuidador/a o paseador/a</option>
          </select>
        </label>
      </div>
      <div class="fila">
        <label class="campo">
          Email
          <input v-model="d.email" type="email" maxlength="120" />
        </label>
        <label class="campo">
          Celular
          <input v-model="d.telefono" inputmode="tel" maxlength="20" placeholder="261 555 1234" />
        </label>
      </div>
      <small class="nota">Con uno de los dos alcanza. Con el celular te armamos el mensaje de WhatsApp.</small>
      <button class="boton" :disabled="enviando || (!d.email.trim() && !d.telefono.trim())">
        {{ enviando ? 'Un momento…' : 'Invitar' }}
      </button>
    </form>
  </section>
</template>

<style scoped>
h3 {
  margin: 0;
  font-size: 1rem;
  color: var(--accion);
}
.lista {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  gap: 0.5rem;
}
.lista li {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
}
.lista small {
  display: block;
  color: var(--texto-suave);
}
.invitacion {
  background: var(--chip-ok-bg);
  color: var(--chip-ok-texto);
}
.invitacion p {
  margin: 0;
}
.acciones {
  display: flex;
  gap: 0.75rem;
  flex-wrap: wrap;
  align-items: center;
}
.nota {
  color: var(--texto-suave);
}
</style>
