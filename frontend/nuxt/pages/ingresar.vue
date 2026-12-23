<script setup lang="ts">
const perfil = usePerfil()
const route = useRoute()
const sesion = useSesion()
const api = useApi()

const modo = ref<'ingresar' | 'registro'>(route.query.modo === 'registro' ? 'registro' : 'ingresar')
const nombre = ref('')
const email = ref('')
const password = ref('')
const cargando = ref(false)
const error = ref('')
const aviso = ref('')

const volver = computed(() => {
  const v = route.query.volver
  return typeof v === 'string' && /^\/(?!\/)/.test(v) ? v : '/'
})

onMounted(() => {
  if (sesion.leer()) navigateTo(volver.value, { replace: true })
})

async function enviar() {
  error.value = ''
  aviso.value = ''
  cargando.value = true
  try {
    if (modo.value === 'ingresar') {
      const s = await api.post<Sesion>('/auth/login', { email: email.value, password: password.value })
      sesion.guardar(s)
    } else {
      const r = await api.post<{ confirmar_email: boolean } & Partial<Sesion>>('/auth/registro', {
        nombre: nombre.value,
        email: email.value,
        password: password.value,
      })
      if (r.confirmar_email) {
        aviso.value = `Te mandamos un mail a ${email.value}. Abrí el link para confirmar la cuenta.`
        return
      }
      sesion.guardar(r as Sesion)
    }
    await api.cargarYo()
    await navigateTo(destinoTrasIngresar(volver.value, perfil, sesion.yo.value), { replace: true })
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo completar'
  } finally {
    cargando.value = false
  }
}

function conGoogle() {
  localStorage.setItem('vete_volver', volver.value)
  window.location.href = sesion.urlGoogle()
}
</script>

<template>
  <main class="pagina">
    <h1>{{ modo === 'ingresar' ? 'Ingresar' : 'Crear cuenta' }}</h1>
    <div class="tarjeta formulario">
      <button class="boton secundario" type="button" @click="conGoogle">Continuar con Google</button>
      <div class="separador">o con tu email</div>
      <form class="formulario" @submit.prevent="enviar">
        <label v-if="modo === 'registro'" class="campo">
          Nombre y apellido
          <input v-model="nombre" required minlength="2" autocomplete="name" />
        </label>
        <label class="campo">
          Email
          <input v-model="email" type="email" required autocomplete="email" />
        </label>
        <label class="campo">
          Contraseña
          <input
            v-model="password"
            type="password"
            required
            :minlength="modo === 'registro' ? 8 : 1"
            :autocomplete="modo === 'registro' ? 'new-password' : 'current-password'"
          />
        </label>
        <p v-if="error" class="mensaje error">{{ error }}</p>
        <p v-if="aviso" class="mensaje ok">{{ aviso }}</p>
        <button class="boton" :disabled="cargando">
          {{ cargando ? 'Un momento…' : modo === 'ingresar' ? 'Ingresar' : 'Crear cuenta' }}
        </button>
      </form>
      <p class="mensaje">
        <template v-if="modo === 'ingresar'">
          ¿No tenés cuenta? <button class="enlace" type="button" @click="modo = 'registro'">Creala acá</button>
        </template>
        <template v-else>
          ¿Ya tenés cuenta? <button class="enlace" type="button" @click="modo = 'ingresar'">Ingresá</button>
        </template>
      </p>
      <p class="mensaje legal-pie">
        Al usar Vete aceptás nuestra <NuxtLink to="/privacidad">política de privacidad</NuxtLink>.
      </p>
    </div>
  </main>
</template>
