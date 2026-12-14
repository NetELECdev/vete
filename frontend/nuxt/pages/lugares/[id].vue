<script setup lang="ts">
const route = useRoute()
const api = useApi()
const sesion = useSesion()
const id = String(route.params.id)

const lugar = ref<Lugar | null>(null)
const error = ref('')
const conSesion = ref(false)
const mia = ref<{ sigue: boolean; comentario: string | null } | null>(null)
const opinion = reactive({ sigue: true, comentario: '' })
const editando = ref(false)
const guardando = ref(false)
const ok = ref('')

useHead(() => ({ title: lugar.value ? `${lugar.value.nombre} · Lugares pet friendly · Vete` : 'Lugar · Vete' }))

const mapsLink = computed(() => {
  const l = lugar.value
  if (!l) return ''
  if (l.lat != null && l.lng != null) return `https://www.google.com/maps/search/?api=1&query=${l.lat},${l.lng}`
  return `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent([l.nombre, l.direccion, l.localidad, l.provincia].filter(Boolean).join(', '))}`
})

async function cargar() {
  try {
    lugar.value = await api.get<Lugar>(`/publico/lugares/${id}`)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
  }
}

async function guardarOpinion(sigue: boolean) {
  opinion.sigue = sigue
  guardando.value = true
  error.value = ''
  try {
    await api.put(`/lugares/${id}/opinion`, { sigue, comentario: opinion.comentario || null })
    mia.value = { sigue, comentario: opinion.comentario || null }
    editando.value = false
    ok.value = '¡Gracias! Así la información se mantiene al día.'
    await cargar()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo guardar'
  } finally {
    guardando.value = false
  }
}

onMounted(async () => {
  conSesion.value = !!sesion.leer()
  await cargar()
  if (conSesion.value && lugar.value) {
    mia.value = await api.get<{ sigue: boolean; comentario: string | null } | null>(`/lugares/${id}/mi-opinion`).catch(() => null)
    if (mia.value) opinion.comentario = mia.value.comentario ?? ''
  }
})
</script>

<template>
  <main class="pagina">
    <NuxtLink to="/lugares" class="volver">← Lugares pet friendly</NuxtLink>
    <p v-if="error && !lugar" class="mensaje error">{{ error }}</p>
    <p v-else-if="!lugar" class="mensaje">Cargando…</p>

    <template v-else>
      <header class="cabecera">
        <span class="icono" aria-hidden="true"><Icono :nombre="ICONO_LUGAR[lugar.categoria] ?? 'map-pin'" /></span>
        <div>
          <h1>{{ lugar.nombre }}</h1>
          <p class="mensaje suave">{{ CATEGORIAS_LUGAR[lugar.categoria] }} · {{ [lugar.direccion, lugar.localidad, lugar.provincia].filter(Boolean).join(', ') }}</p>
        </div>
      </header>
      <p v-if="lugar.es_prueba" class="mensaje suave">Lugar de prueba: no existe.</p>

      <div class="tarjeta datos">
        <p><strong>Aceptan:</strong> {{ lugar.especies.map((e) => ESPECIES_LUGAR[e]).join(', ') }}</p>
        <p v-if="lugar.condiciones"><strong>Condiciones:</strong> {{ lugar.condiciones }}</p>
        <p v-if="lugar.descripcion" class="descripcion">{{ lugar.descripcion }}</p>
        <p class="confirmaciones">
          <template v-if="lugar.confirman || lugar.niegan">
            <span v-if="lugar.confirman"><Icono nombre="thumb-up" /> {{ lugar.confirman }} {{ lugar.confirman === 1 ? 'persona confirmó' : 'personas confirmaron' }} que acepta mascotas</span>
            <span v-if="lugar.niegan" class="alerta"><Icono nombre="alert-triangle" /> {{ lugar.niegan }} {{ lugar.niegan === 1 ? 'dice' : 'dicen' }} que ya no</span>
            <small v-if="lugar.ultima_opinion">Última opinión: {{ fechaCorta(lugar.ultima_opinion) }}</small>
          </template>
          <small v-else>Todavía nadie lo confirmó. Antes de ir, consultá con el lugar.</small>
        </p>
      </div>

      <div class="botones">
        <a class="boton" :href="mapsLink" target="_blank" rel="noopener">Cómo llegar</a>
        <a v-if="lugar.telefono" class="boton secundario" :href="`tel:${lugar.telefono}`">Llamar</a>
        <a v-if="lugar.web" class="boton secundario" :href="lugar.web" target="_blank" rel="noopener nofollow">Web</a>
        <a v-if="lugar.instagram" class="boton secundario" :href="`https://www.instagram.com/${lugar.instagram}/`" target="_blank" rel="noopener nofollow">Instagram</a>
      </div>

      <ClientOnly v-if="lugar.lat != null">
        <MapaLugares :items="[lugar]" alto="240px" />
      </ClientOnly>

      <section class="tarjeta formulario">
        <h2>¿Fuiste con tu mascota?</h2>
        <p v-if="ok" class="mensaje ok">{{ ok }}</p>
        <template v-if="!conSesion">
          <p class="mensaje"><NuxtLink :to="{ path: '/ingresar', query: { volver: `/lugares/${id}` } }">Ingresá</NuxtLink> para contar si sigue aceptando mascotas.</p>
        </template>
        <template v-else-if="mia && !editando">
          <p class="mensaje">Dijiste que {{ mia.sigue ? 'sí acepta mascotas' : 'ya no acepta mascotas' }}{{ mia.comentario ? `: "${mia.comentario}"` : '.' }}</p>
          <button class="enlace" type="button" @click="editando = true">Cambiar mi opinión</button>
        </template>
        <template v-else>
          <label class="campo">
            Comentario (opcional)
            <input v-model="opinion.comentario" maxlength="300" placeholder="Ej.: nos dieron agua y un lugar a la sombra" />
          </label>
          <div class="botones">
            <button class="boton" type="button" :disabled="guardando" @click="guardarOpinion(true)"><Icono nombre="thumb-up" /> Sí, acepta mascotas</button>
            <button class="boton secundario" type="button" :disabled="guardando" @click="guardarOpinion(false)"><Icono nombre="alert-triangle" /> Ya no las acepta</button>
          </div>
        </template>
        <p v-if="error" class="mensaje error">{{ error }}</p>
      </section>

      <section v-if="lugar.opiniones?.length" class="opiniones">
        <h2>Lo que cuenta la comunidad</h2>
        <article v-for="(o, i) in lugar.opiniones" :key="i" class="opinion">
          <strong><Icono :nombre="o.sigue ? 'thumb-up' : 'alert-triangle'" /> {{ o.autor }}</strong>
          <small>{{ fechaCorta(o.fecha) }}</small>
          <p v-if="o.comentario">{{ o.comentario }}</p>
        </article>
      </section>
    </template>
  </main>
</template>

<style scoped>
.volver {
  display: inline-block;
  margin-bottom: 0.75rem;
  color: var(--accion);
}
.cabecera {
  display: flex;
  gap: 0.75rem;
  align-items: center;
  margin-bottom: 0.75rem;
}
.cabecera h1 {
  margin: 0;
}
.icono {
  display: grid;
  place-items: center;
  flex-shrink: 0;
  width: 64px;
  height: 64px;
  border-radius: 50%;
  font-size: 2rem;
  background: var(--acento-suave);
}
.suave {
  color: var(--texto-suave);
}
.datos p {
  margin: 0 0 0.5rem;
}
.descripcion {
  white-space: pre-line;
}
.confirmaciones {
  display: grid;
  gap: 0.2rem;
  font-size: 0.9rem;
}
.confirmaciones small {
  color: var(--texto-suave);
}
.alerta {
  color: var(--peligro);
}
.botones {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin: 0.75rem 0;
}
section {
  margin-top: 1rem;
}
section h2 {
  margin: 0;
  font-size: 1.1rem;
}
.mensaje a {
  color: var(--accion);
}
.opinion {
  display: grid;
  gap: 0.1rem;
  padding: 0.6rem 0;
  border-top: 1px solid var(--borde);
}
.opinion small {
  color: var(--texto-suave);
}
.opinion p {
  margin: 0.2rem 0 0;
}
</style>
