<script setup lang="ts">
definePageMeta({ middleware: ['auth', 'admin'] })
useHead({ title: 'Lugares pet friendly · Admin · Vete' })

const ESTADOS: Record<string, string> = { pendiente: 'Pendientes', aprobado: 'Publicados', rechazado: 'Rechazados', oculto: 'Ocultos' }

const api = useApi()
const estado = ref('pendiente')
const lista = ref<Lugar[] | null>(null)
const error = ref('')
const editando = ref<string | null>(null)
const nuevo = ref(false)
const guardando = ref(false)
const motivos = reactive<Record<string, string>>({})

async function cargar() {
  error.value = ''
  try {
    lista.value = await api.get<Lugar[]>(`/admin/lugares?estado=${estado.value}`)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
  }
}

async function cambiar(l: Lugar, nuevoEstado: string) {
  try {
    await api.post(`/admin/lugares/${l.id}/estado`, { estado: nuevoEstado, motivo: motivos[l.id] || null })
    await cargar()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cambiar'
  }
}

async function guardarEdicion(id: string, datos: DatosLugar) {
  guardando.value = true
  error.value = ''
  try {
    await api.put(`/admin/lugares/${id}`, datos)
    editando.value = null
    await cargar()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo guardar'
  } finally {
    guardando.value = false
  }
}

async function crear(datos: DatosLugar) {
  guardando.value = true
  error.value = ''
  try {
    await api.post('/lugares', datos)
    nuevo.value = false
    estado.value = 'aprobado'
    await cargar()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo crear'
  } finally {
    guardando.value = false
  }
}

watch(estado, cargar)
onMounted(cargar)
</script>

<template>
  <main class="pagina">
    <NuxtLink to="/inicio" class="volver">← Mi cuenta</NuxtLink>
    <h1>Lugares pet friendly</h1>

    <div class="arriba">
      <select v-model="estado" aria-label="Estado">
        <option v-for="(t, k) in ESTADOS" :key="k" :value="k">{{ t }}</option>
      </select>
      <button v-if="!nuevo" class="boton" type="button" @click="nuevo = true">＋ Agregar lugar</button>
    </div>
    <div v-if="nuevo" class="tarjeta">
      <LugarForm :guardando="guardando" :error="error" texto-boton="Publicar" @guardar="crear" @cancelar="nuevo = false" />
    </div>

    <p v-if="error && !nuevo && !editando" class="mensaje error">{{ error }}</p>
    <p v-if="!lista" class="mensaje">Cargando…</p>
    <p v-else-if="!lista.length" class="mensaje">No hay lugares en este estado.</p>

    <article v-for="l in lista ?? []" :key="l.id" class="tarjeta lugar">
      <template v-if="editando === l.id">
        <LugarForm :inicial="l" :guardando="guardando" :error="error" texto-boton="Guardar" @guardar="(d) => guardarEdicion(l.id, d)" @cancelar="editando = null" />
      </template>
      <template v-else>
        <strong><Icono :nombre="ICONO_LUGAR[l.categoria]" /> {{ l.nombre }}</strong>
        <small>{{ CATEGORIAS_LUGAR[l.categoria] }} · {{ [l.direccion, l.localidad, l.provincia].filter(Boolean).join(', ') }}</small>
        <small>Aceptan: {{ l.especies.map((e) => ESPECIES_LUGAR[e]).join(', ') }}{{ l.condiciones ? ` · ${l.condiciones}` : '' }}</small>
        <p v-if="l.descripcion">{{ l.descripcion }}</p>
        <small>
          Propuso: {{ l.autor?.nombre ?? '—' }}{{ l.autor?.email ? ` (${l.autor.email})` : '' }} · {{ fechaCorta(l.creado_en) }}
          · {{ l.lat != null ? 'con ubicación' : 'sin ubicación' }} · <Icono nombre="thumb-up" /> {{ l.confirman }} <Icono nombre="alert-triangle" /> {{ l.niegan }}
        </small>
        <small v-if="l.motivo">Motivo: {{ l.motivo }}</small>
        <label v-if="estado !== 'rechazado' && estado !== 'oculto'" class="campo">
          Motivo si lo rechazás u ocultás (le llega a quien lo propuso)
          <input v-model="motivos[l.id]" maxlength="300" />
        </label>
        <div class="botones">
          <button v-if="estado !== 'aprobado'" class="boton" type="button" @click="cambiar(l, 'aprobado')">Publicar</button>
          <button v-if="estado === 'pendiente'" class="boton secundario" type="button" @click="cambiar(l, 'rechazado')">Rechazar</button>
          <button v-if="estado === 'aprobado'" class="boton secundario" type="button" @click="cambiar(l, 'oculto')">Ocultar</button>
          <button class="enlace" type="button" @click="editando = l.id">Editar datos</button>
          <NuxtLink v-if="estado === 'aprobado'" class="enlace" :to="`/lugares/${l.id}`">Ver</NuxtLink>
        </div>
      </template>
    </article>
  </main>
</template>

<style scoped>
.volver {
  display: inline-block;
  margin-bottom: 0.75rem;
  color: var(--accion);
}
.arriba {
  display: flex;
  justify-content: space-between;
  gap: 0.75rem;
  margin-bottom: 1rem;
}
.arriba select {
  font: inherit;
  padding: 0.5rem;
  border-radius: var(--radio-control);
  border: 1px solid var(--borde);
  background: var(--bg);
  color: var(--texto);
}
.lugar {
  display: grid;
  gap: 0.3rem;
  margin-bottom: 0.75rem;
}
.lugar small {
  color: var(--texto-suave);
}
.lugar p {
  margin: 0.2rem 0;
  white-space: pre-line;
}
.botones {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
  align-items: center;
}
</style>
