<script setup lang="ts">
useHead({ title: 'Sumar un lugar pet friendly · Vete' })

const api = useApi()
const sesion = useSesion()
const route = useRoute()
const conSesion = ref(false)
const guardando = ref(false)
const error = ref('')
const listo = ref<{ aprobado: boolean; id: string } | null>(null)

async function guardar(datos: DatosLugar) {
  guardando.value = true
  error.value = ''
  try {
    const r = await api.post<{ id: string; estado: string }>('/lugares', datos)
    listo.value = { aprobado: r.estado === 'aprobado', id: r.id }
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo enviar'
  } finally {
    guardando.value = false
  }
}

onMounted(() => {
  conSesion.value = !!sesion.leer()
})
</script>

<template>
  <main class="pagina">
    <NuxtLink to="/lugares" class="volver">← Lugares pet friendly</NuxtLink>
    <h1>Sumar un lugar</h1>
    <section v-if="!conSesion" class="tarjeta formulario">
      <p>Para sumar un lugar tenés que ingresar con tu cuenta.</p>
      <NuxtLink class="boton" :to="{ path: '/ingresar', query: { volver: route.fullPath } }">Ingresar</NuxtLink>
    </section>
    <section v-else-if="listo" class="tarjeta formulario">
      <p v-if="listo.aprobado">Listo, ya está publicado.</p>
      <p v-else>¡Gracias! Lo revisamos y te avisamos por email cuando esté publicado.</p>
      <div class="botones">
        <NuxtLink v-if="listo.aprobado" class="boton" :to="`/lugares/${listo.id}`">Ver el lugar</NuxtLink>
        <button class="boton secundario" type="button" @click="listo = null">Sumar otro</button>
      </div>
    </section>
    <template v-else>
      <p class="mensaje suave">Contanos de un lugar que acepte mascotas. Lo revisamos antes de publicarlo.</p>
      <div class="tarjeta">
        <LugarForm :guardando="guardando" :error="error" texto-boton="Enviar" @guardar="guardar" @cancelar="navigateTo('/lugares')" />
      </div>
    </template>
  </main>
</template>

<style scoped>
.volver {
  display: inline-block;
  margin-bottom: 0.75rem;
  color: var(--accion);
}
.suave {
  color: var(--texto-suave);
  margin-bottom: 0.75rem;
}
.botones {
  display: flex;
  gap: 0.5rem;
}
</style>
