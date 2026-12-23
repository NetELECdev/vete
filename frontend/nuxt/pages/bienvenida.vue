<script setup lang="ts">
definePageMeta({ middleware: 'auth' })
useHead({ title: 'Bienvenida · Vete' })

const sesion = useSesion()
const perfil = usePerfil()
const api = useApi()
const listo = ref(false)
const mascotas = ref(false)
const negocio = ref(false)

const nombre = computed(() => sesion.yo.value?.usuario.nombre?.split(' ')[0] ?? '')
const usuarioId = computed(() => sesion.yo.value?.usuario.id)

onMounted(async () => {
  const yo = sesion.yo.value
  if (!yo || yo.prestadores.length || yo.usuario.rol === 'admin' || bienvenidaHecha(yo.usuario.id)) {
    await navigateTo(perfil.actual.value?.inicio ?? '/', { replace: true })
    return
  }
  const tiene = await api.get<unknown[]>('/mis-mascotas').catch(() => [])
  if (tiene.length) {
    marcarBienvenida(yo.usuario.id)
    await navigateTo('/', { replace: true })
    return
  }
  listo.value = true
})

async function seguir() {
  marcarBienvenida(usuarioId.value)
  perfil.guardar('tutor')
  if (mascotas.value) await navigateTo(negocio.value ? '/inicio?nueva=1&luego=negocio' : '/inicio?nueva=1')
  else if (negocio.value) await navigateTo('/negocio/nuevo')
}

async function saltar() {
  marcarBienvenida(usuarioId.value)
  await navigateTo('/', { replace: true })
}
</script>

<template>
  <main class="pagina bienvenida">
    <p v-if="!listo" class="mensaje">Cargando…</p>
    <template v-else>
      <span class="logo"><Icono nombre="paw" tam="34" /></span>
      <h1>¡Hola{{ nombre ? `, ${nombre}` : '' }}! ¿Para qué vas a usar Vete?</h1>
      <p class="suave">Podés elegir las dos. Lo que no elijas ahora lo podés sumar cuando quieras desde Mi cuenta.</p>

      <label class="tarjeta opcion" :class="{ elegida: mascotas }">
        <input v-model="mascotas" type="checkbox" />
        <span class="icono"><Icono nombre="dog" tam="28" /></span>
        <span class="texto">
          <strong>Tengo mascotas</strong>
          <small>Vacunas, turnos, chapita QR, cuidados y todo lo de tus mascotas en un lugar.</small>
        </span>
      </label>

      <label class="tarjeta opcion" :class="{ elegida: negocio }">
        <input v-model="negocio" type="checkbox" />
        <span class="icono"><Icono nombre="building-store" tam="28" /></span>
        <span class="texto">
          <strong>Tengo un negocio o doy servicios</strong>
          <small>Veterinaria, pet shop, paseos, guardería, peluquería, adiestramiento o refugio.</small>
        </span>
      </label>

      <button class="boton" type="button" :disabled="!mascotas && !negocio" @click="seguir">Seguir</button>
      <button class="enlace" type="button" @click="saltar">Saltar por ahora</button>
    </template>
  </main>
</template>

<style scoped>
.bienvenida {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 0.85rem;
  max-width: 34rem;
  margin-inline: auto;
}
.bienvenida h1,
.suave {
  margin: 0;
}
.suave {
  color: var(--texto-suave);
}
.logo {
  display: grid;
  place-items: center;
  width: 60px;
  height: 60px;
  border-radius: var(--radio-icono);
  background: var(--acento-suave);
  color: var(--marca);
}
.opcion {
  display: grid;
  grid-template-columns: auto auto minmax(0, 1fr);
  align-items: center;
  gap: 0.85rem;
  cursor: pointer;
  border: 2px solid transparent;
}
.opcion.elegida {
  border-color: var(--accion);
}
.opcion input {
  width: 1.2rem;
  height: 1.2rem;
  accent-color: var(--accion);
}
.icono {
  display: grid;
  place-items: center;
  width: 50px;
  height: 50px;
  border-radius: var(--radio-icono);
  background: var(--superficie-2);
}
.texto {
  display: grid;
  gap: 0.2rem;
}
.texto small {
  color: var(--texto-suave);
}
.boton:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
.enlace {
  justify-self: center;
  background: none;
  border: 0;
  font: inherit;
  color: var(--accion);
  text-decoration: underline;
  cursor: pointer;
}
</style>
