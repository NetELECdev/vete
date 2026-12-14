<script setup lang="ts">
definePageMeta({ middleware: ['auth', 'admin'] })
useHead({ title: 'Contenidos · Vete' })

const api = useApi()
const vista = ref<'vete' | 'negocios'>('vete')
const lista = ref<Contenido[] | null>(null)
const error = ref('')
const motivo = ref('')

async function cargar() {
  error.value = ''
  try {
    lista.value = await api.get<Contenido[]>('/admin/contenidos?vista=negocios')
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
  }
}

async function moderar(c: Contenido, estado: 'oculto' | 'publicado') {
  if (estado === 'oculto' && !motivo.value.trim()) {
    error.value = 'Escribí el motivo arriba antes de ocultar: lo ve el negocio'
    return
  }
  try {
    await api.post(`/admin/contenidos/${c.id}/moderar`, { estado, motivo: motivo.value.trim() || null })
    motivo.value = ''
    await cargar()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo guardar'
  }
}

watch(vista, (v) => v === 'negocios' && cargar())
</script>

<template>
  <main class="pagina">
    <h1>Contenidos</h1>
    <div class="selector">
      <button type="button" :class="{ activa: vista === 'vete' }" @click="vista = 'vete'">Escritos por Vete</button>
      <button type="button" :class="{ activa: vista === 'negocios' }" @click="vista = 'negocios'">De los negocios</button>
    </div>

    <ContenidosEditor v-if="vista === 'vete'" base="/admin/contenidos" puede-escribir puede-borrar />

    <section v-else class="formulario">
      <label class="campo">
        Motivo para ocultar (lo ve el negocio)
        <input v-model="motivo" maxlength="300" placeholder="Ej.: da indicaciones de medicación sin consulta" />
      </label>
      <p v-if="error" class="mensaje error">{{ error }}</p>
      <p v-if="!lista" class="mensaje">Cargando…</p>
      <p v-else-if="!lista.length" class="mensaje">Los negocios todavía no escribieron contenidos.</p>
      <div v-for="c in lista ?? []" :key="c.id" class="tarjeta item">
        <span>
          <strong><Icono :nombre="ICONO_CONTENIDO[c.tipo]" /> {{ c.titulo }}</strong>
          <small>{{ c.autor?.nombre }} · {{ TIPOS_CONTENIDO[c.tipo] }} · {{ c.estado }}</small>
          <small v-if="c.oculto_motivo">Motivo: {{ c.oculto_motivo }}</small>
        </span>
        <span class="fila">
          <NuxtLink v-if="c.estado === 'publicado'" :to="`/aprender/${c.id}`">Ver</NuxtLink>
          <button v-if="c.estado === 'publicado'" class="enlace peligro" type="button" @click="moderar(c, 'oculto')">Ocultar</button>
          <button v-if="c.estado === 'oculto'" class="enlace" type="button" @click="moderar(c, 'publicado')">Volver a mostrar</button>
        </span>
      </div>
    </section>
  </main>
</template>

<style scoped>
.selector {
  display: flex;
  gap: 0.25rem;
  margin-bottom: 1rem;
}
.selector button {
  border: 1px solid var(--borde);
  background: var(--superficie);
  color: var(--texto);
  padding: 0.35rem 0.8rem;
  border-radius: 999px;
  cursor: pointer;
}
.selector button.activa {
  background: var(--accion);
  color: var(--accion-texto);
}
.item {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  align-items: center;
}
.item small {
  display: block;
  color: var(--texto-suave);
}
.item a {
  color: var(--accion);
}
.peligro {
  color: var(--peligro);
}
</style>
