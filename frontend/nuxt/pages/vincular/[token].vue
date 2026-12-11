<script setup lang="ts">
useHead({ title: 'Sumar mascota · Vete', meta: [{ name: 'referrer', content: 'no-referrer' }] })

const route = useRoute()
const api = useApi()
const sesion = useSesion()
const datos = ref<{ mascota: { nombre: string; especie: string }; rol: string; invitador: string | null; negocios: string[] } | null>(null)
const error = ref('')
const conSesion = ref(false)
const aceptando = ref(false)
const token = computed(() => String(route.params.token || ''))

onMounted(async () => {
  conSesion.value = !!sesion.leer()
  if (!/^[A-Za-z0-9_-]{20,100}$/.test(token.value)) {
    error.value = 'El link no es válido o ya se usó'
    return
  }
  try {
    datos.value = await api.get(`/vincular/${token.value}`)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo abrir el link'
  }
})

async function aceptar() {
  aceptando.value = true
  error.value = ''
  try {
    const r = await api.post<{ mascota_id: string }>(`/vincular/${token.value}`)
    await navigateTo(`/mascota/${r.mascota_id}`, { replace: true })
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo sumar la mascota'
  } finally {
    aceptando.value = false
  }
}
</script>

<template>
  <main class="pagina">
    <h1>Sumar mascota</h1>
    <p v-if="!datos && !error" class="mensaje">Cargando…</p>
    <div v-if="datos" class="tarjeta formulario">
      <p v-if="datos.rol !== 'titular'">
        <strong>{{ datos.invitador || 'El tutor' }}</strong> te comparte a <strong>{{ datos.mascota.nombre }}</strong>
        ({{ ESPECIES[datos.mascota.especie] ?? datos.mascota.especie }}) como
        {{ datos.rol === 'cuidador' ? 'cuidador/a' : 'familiar' }}.
      </p>
      <p v-else>
        <strong>{{ datos.negocios.join(', ') || 'Una veterinaria' }}</strong> te invita a tener la libreta de
        <strong>{{ datos.mascota.nombre }}</strong> ({{ ESPECIES[datos.mascota.especie] ?? datos.mascota.especie }}) en tu cuenta.
      </p>
      <p class="mensaje">Vas a ver sus vacunas, su peso, sus atenciones y sus turnos.</p>
      <button v-if="conSesion" class="boton" :disabled="aceptando" @click="aceptar">
        {{ aceptando ? 'Un momento…' : `Sumar a ${datos.mascota.nombre}` }}
      </button>
      <template v-else>
        <NuxtLink class="boton" :to="{ path: '/ingresar', query: { volver: route.fullPath } }">Ingresar para sumarla</NuxtLink>
        <NuxtLink class="boton secundario" :to="{ path: '/ingresar', query: { volver: route.fullPath, modo: 'registro' } }">
          Crear cuenta
        </NuxtLink>
      </template>
    </div>
    <p v-if="error" class="mensaje error">{{ error }}</p>
  </main>
</template>
