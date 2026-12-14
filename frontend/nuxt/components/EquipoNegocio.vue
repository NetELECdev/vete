<script setup lang="ts">
interface Miembro {
  id: string
  rol: string
  matricula: string | null
  activo: boolean
  usuario: { id: string; nombre: string | null; email: string | null } | null
}
interface Invitacion {
  id: string
  email: string
  rol: string
  vence_en: string
}

const props = defineProps<{ prestadorId: string; nombreNegocio: string; esTitular: boolean }>()
const api = useApi()
const miembros = ref<Miembro[]>([])
const invitaciones = ref<Invitacion[]>([])
const error = ref('')
const nueva = reactive({ email: '', rol: 'profesional', matricula: '' })
const enviando = ref(false)
const link = ref('')
const copiado = ref(false)
const base = computed(() => `/prestadores/${props.prestadorId}`)

async function cargar() {
  try {
    const r = await api.get<{ miembros: Miembro[]; invitaciones: Invitacion[] }>(`${base.value}/equipo`)
    miembros.value = r.miembros
    invitaciones.value = r.invitaciones
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar el equipo'
  }
}

async function invitar() {
  error.value = ''
  link.value = ''
  copiado.value = false
  enviando.value = true
  try {
    const r = await api.post<{ link: string }>(`${base.value}/invitaciones`, {
      email: nueva.email,
      rol: nueva.rol,
      matricula: nueva.matricula || null,
    })
    link.value = r.link
    nueva.email = ''
    nueva.matricula = ''
    await cargar()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo crear la invitación'
  } finally {
    enviando.value = false
  }
}

async function copiar() {
  await navigator.clipboard.writeText(link.value)
  copiado.value = true
}

const linkWhatsapp = computed(
  () =>
    `https://wa.me/?text=${encodeURIComponent(`Te invito a sumarte a ${props.nombreNegocio} en Vete: ${link.value}`)}`,
)

async function cancelar(inv: Invitacion) {
  error.value = ''
  try {
    await api.pedir(`${base.value}/invitaciones/${inv.id}`, { method: 'DELETE' })
    invitaciones.value = invitaciones.value.filter((x) => x.id !== inv.id)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cancelar'
  }
}

async function cambiar(m: Miembro, cambios: Partial<Pick<Miembro, 'rol' | 'activo'>>) {
  error.value = ''
  try {
    await api.put(`${base.value}/miembros/${m.id}`, {
      rol: cambios.rol ?? m.rol,
      matricula: m.matricula,
      activo: cambios.activo ?? m.activo,
    })
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cambiar'
  }
  await cargar()
}

onMounted(cargar)
</script>

<template>
  <section class="formulario">
    <p v-if="error" class="mensaje error">{{ error }}</p>

    <article v-for="m in miembros" :key="m.id" class="tarjeta miembro" :class="{ inactivo: !m.activo }">
      <div>
        <strong>{{ m.usuario?.nombre || m.usuario?.email }}</strong>
        <small>{{ m.usuario?.email }}{{ m.matricula ? ` · MP ${m.matricula}` : '' }}{{ m.activo ? '' : ' · dado de baja' }}</small>
      </div>
      <div v-if="esTitular" class="controles">
        <select :value="m.rol" @change="cambiar(m, { rol: ($event.target as HTMLSelectElement).value })">
          <option v-for="(t, clave) in ROLES_EQUIPO" :key="clave" :value="clave">{{ t }}</option>
        </select>
        <button class="enlace" type="button" @click="cambiar(m, { activo: !m.activo })">
          {{ m.activo ? 'Dar de baja' : 'Reactivar' }}
        </button>
      </div>
      <span v-else class="etiqueta">{{ ROLES_EQUIPO[m.rol] ?? m.rol }}</span>
    </article>

    <template v-if="esTitular">
      <h3>Invitar a alguien</h3>
      <form class="tarjeta formulario" @submit.prevent="invitar">
        <label class="campo">
          Email de la persona
          <input v-model="nueva.email" type="email" required />
        </label>
        <div class="fila">
          <label class="campo">
            Rol
            <select v-model="nueva.rol">
              <option v-for="(t, clave) in ROLES_EQUIPO" :key="clave" :value="clave">{{ t }}</option>
            </select>
          </label>
          <label class="campo">
            Matrícula (opcional)
            <input v-model="nueva.matricula" maxlength="40" />
          </label>
        </div>
        <button class="boton" :disabled="enviando">{{ enviando ? 'Creando…' : 'Crear invitación' }}</button>
        <div v-if="link" class="link">
          <p class="mensaje ok">Listo. Mandale este link; vence en 7 días y solo sirve para ese email.</p>
          <input :value="link" readonly @focus="($event.target as HTMLInputElement).select()" />
          <div class="acciones">
            <button class="boton secundario" type="button" @click="copiar">{{ copiado ? 'Copiado' : 'Copiar link' }}</button>
            <a class="boton secundario" :href="linkWhatsapp" target="_blank" rel="noopener noreferrer">Mandar por WhatsApp</a>
          </div>
        </div>
      </form>

      <template v-if="invitaciones.length">
        <h3>Invitaciones pendientes</h3>
        <article v-for="i in invitaciones" :key="i.id" class="tarjeta miembro">
          <div>
            <strong>{{ i.email }}</strong>
            <small>{{ ROLES_EQUIPO[i.rol] ?? i.rol }} · vence {{ new Date(i.vence_en).toLocaleDateString('es-AR') }}</small>
          </div>
          <button class="enlace" type="button" @click="cancelar(i)">Cancelar</button>
        </article>
      </template>
    </template>
  </section>
</template>

<style scoped>
h3 {
  font-size: 1rem;
  color: var(--texto-suave);
  margin: 1rem 0 0;
}
.miembro {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
}
.miembro small {
  display: block;
  color: var(--texto-suave);
}
.inactivo {
  opacity: 0.6;
}
.controles {
  display: grid;
  gap: 0.3rem;
  justify-items: end;
}
.controles select {
  font: inherit;
  padding: 0.3rem;
  border-radius: 6px;
  border: 1px solid var(--borde);
  background: var(--bg);
  color: var(--texto);
}
.link {
  display: grid;
  gap: 0.5rem;
}
.link input {
  font: inherit;
  font-size: 0.85rem;
  padding: 0.5rem;
  border: 1px solid var(--borde);
  border-radius: var(--radio-control);
  background: var(--bg);
  color: var(--texto);
}
.acciones {
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
}
</style>
