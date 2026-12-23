<script setup lang="ts">
interface Plan {
  puede: boolean
  bloqueos: string[]
  quedan_con_otros: string[]
  quedan_en_vete: { nombre: string; donde: string[] }[]
  se_borran: string[]
  negocios_a_suspender: string[]
}

const api = useApi()
const sesion = useSesion()
const abierto = ref(false)
const plan = ref<Plan | null>(null)
const email = ref('')
const error = ref('')
const borrando = ref(false)
const coincide = computed(() => email.value.trim().toLowerCase() === (sesion.yo.value?.usuario.email ?? '').toLowerCase())
const lista = (xs: string[]) => (xs.length > 1 ? `${xs.slice(0, -1).join(', ')} y ${xs.at(-1)}` : xs[0] ?? '')

async function abrir() {
  abierto.value = true
  error.value = ''
  plan.value = null
  try {
    plan.value = await api.get<Plan>('/mi-cuenta/borrado')
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo revisar la cuenta'
  }
}

async function borrar() {
  borrando.value = true
  error.value = ''
  try {
    await api.post('/mi-cuenta/borrar', { email: email.value.trim() })
    sesion.cerrar()
    try {
      localStorage.removeItem('vete_perfil')
    } catch {
      /* sin almacenamiento */
    }
    await navigateTo('/?cuenta=borrada', { replace: true })
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo borrar la cuenta'
  } finally {
    borrando.value = false
  }
}
</script>

<template>
  <section class="borrar">
    <button v-if="!abierto" class="enlace peligro" type="button" @click="abrir">Borrar mi cuenta</button>
    <div v-else class="tarjeta formulario caja">
      <h2>Borrar mi cuenta</h2>
      <p v-if="!plan && !error" class="mensaje">Revisando tu cuenta…</p>
      <p v-if="error" class="mensaje error">{{ error }}</p>

      <template v-if="plan">
        <template v-if="!plan.puede">
          <p>Antes de borrar la cuenta hay que resolver esto:</p>
          <ul>
            <li v-for="(b, i) in plan.bloqueos" :key="i">{{ b }}</li>
          </ul>
        </template>
        <template v-else>
          <p>Se borran tu cuenta y tus datos: perfil, avisos, solicitudes, reseñas, aportes, puntos y conversaciones. <strong>No se puede deshacer.</strong></p>
          <ul>
            <li v-if="plan.se_borran.length">Se borra todo lo de {{ lista(plan.se_borran) }}.</li>
            <li v-if="plan.quedan_con_otros.length">{{ lista(plan.quedan_con_otros) }} {{ plan.quedan_con_otros.length > 1 ? 'quedan' : 'queda' }} con su familia en Vete.</li>
            <li v-for="m in plan.quedan_en_vete" :key="m.nombre">
              La historia clínica de {{ m.nombre }} queda en {{ lista(m.donde) }}, porque es un registro del profesional. Se borran sus cuidados, gastos, chapita, carnets y foto.
            </li>
            <li v-if="plan.negocios_a_suspender.length">{{ lista(plan.negocios_a_suspender) }} deja de aparecer en Vete. Sus registros se conservan.</li>
          </ul>
          <label class="campo">
            Para confirmar, escribí tu email ({{ sesion.yo.value?.usuario.email }})
            <input v-model="email" type="email" autocomplete="off" />
          </label>
          <div class="acciones">
            <button class="boton boton-peligro" type="button" :disabled="!coincide || borrando" @click="borrar">
              {{ borrando ? 'Borrando…' : 'Borrar mi cuenta para siempre' }}
            </button>
            <button class="boton secundario" type="button" @click="abierto = false">Cancelar</button>
          </div>
        </template>
        <button v-if="!plan.puede" class="boton secundario" type="button" @click="abierto = false">Cerrar</button>
      </template>
    </div>
  </section>
</template>

<style scoped>
.borrar {
  margin-top: 1.5rem;
}
.peligro {
  color: var(--peligro);
  background: none;
  border: 0;
  font: inherit;
  text-decoration: underline;
  cursor: pointer;
  padding: 0;
}
.caja h2 {
  margin: 0;
  color: var(--peligro);
}
.caja p,
.caja ul {
  margin: 0;
}
.caja ul {
  padding-left: 1.2rem;
  display: grid;
  gap: 0.35rem;
}
.acciones {
  display: flex;
  flex-wrap: wrap;
  gap: 0.6rem;
}
.boton-peligro {
  background: var(--peligro);
  border-color: var(--peligro);
  color: #fff;
}
.boton-peligro:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
</style>
