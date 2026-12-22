<script setup lang="ts">
definePageMeta({ middleware: ['auth', 'admin'] })
useHead({ title: 'Moderación · Admin · Vete' })

interface Resena {
  id: string
  puntaje: number
  comentario: string | null
  reporte_motivo: string | null
  creado_en: string
  negocio: { id: string; nombre: string } | null
  usuario: { nombre: string | null; email: string | null } | null
}
interface Perdida {
  id: string
  tipo: 'perdida' | 'encontrada'
  nombre: string | null
  especie: string
  descripcion: string
  zona: string | null
  reportes: number
  creado_en: string
}
interface Memorial {
  mascota_id: string
  mensaje: string | null
  velas: number
  creado_en: string
  mascota: { nombre: string; especie: string } | null
}
interface Opinion {
  id: string
  sigue: boolean
  comentario: string
  creado_en: string
  lugar: { id: string; nombre: string } | null
}
interface Moderacion {
  dias: number
  perdidas: Perdida[]
  memoriales: Memorial[]
  opiniones: Opinion[]
}

const api = useApi()
const resenas = ref<Resena[] | null>(null)
const datos = ref<Moderacion | null>(null)
const error = ref('')
const seccion = ref<'resenas' | 'perdidas' | 'memoriales' | 'opiniones'>('resenas')

async function cargar() {
  error.value = ''
  try {
    const [r, m] = await Promise.all([api.get<Resena[]>('/admin/resenas'), api.get<Moderacion>('/admin/moderacion')])
    resenas.value = r
    datos.value = m
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
  }
}

async function accion(ruta: string, cuerpo?: unknown) {
  error.value = ''
  try {
    await api.post(ruta, cuerpo)
    await cargar()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo guardar'
  }
}

const motivoPerdida = reactive<Record<string, string>>({})
const SECCIONES = computed(() => [
  { clave: 'resenas' as const, texto: 'Reseñas', n: resenas.value?.length ?? 0 },
  { clave: 'perdidas' as const, texto: 'Perdidas', n: datos.value?.perdidas.length ?? 0 },
  { clave: 'memoriales' as const, texto: 'Memoriales', n: datos.value?.memoriales.length ?? 0 },
  { clave: 'opiniones' as const, texto: 'Opiniones', n: datos.value?.opiniones.length ?? 0 },
])

onMounted(() => {
  const s = useRoute().query.ver
  if (s === 'perdidas' || s === 'memoriales' || s === 'opiniones') seccion.value = s
  cargar()
})
</script>

<template>
  <main class="pagina moderacion">
    <h1>Moderación</h1>
    <nav class="pestanias">
      <button v-for="s in SECCIONES" :key="s.clave" type="button" :class="{ activa: seccion === s.clave }" @click="seccion = s.clave">
        {{ s.texto }}<template v-if="s.n"> ({{ s.n }})</template>
      </button>
    </nav>
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-if="!datos || !resenas" class="mensaje">Cargando…</p>

    <template v-else-if="seccion === 'resenas'">
      <p v-if="!resenas.length" class="mensaje">No hay reseñas reportadas.</p>
      <article v-for="r in resenas" :key="r.id" class="tarjeta item">
        <header>
          <Estrellas :valor="r.puntaje" />
          <small>{{ r.negocio?.nombre }} · {{ r.usuario?.nombre || r.usuario?.email }} · {{ fechaCorta(r.creado_en) }}</small>
        </header>
        <p v-if="r.comentario">{{ r.comentario }}</p>
        <p class="suave"><b>Motivo del reporte:</b> {{ r.reporte_motivo }}</p>
        <div class="acciones">
          <button class="boton" type="button" @click="accion(`/admin/resenas/${r.id}`, { oculta: true })">Ocultar</button>
          <button class="boton secundario" type="button" @click="accion(`/admin/resenas/${r.id}`, { oculta: false })">Mantener publicada</button>
        </div>
      </article>
    </template>

    <template v-else-if="seccion === 'perdidas'">
      <p v-if="!datos.perdidas.length" class="mensaje">No hay avisos reportados.</p>
      <article v-for="p in datos.perdidas" :key="p.id" class="tarjeta item">
        <header>
          <strong>{{ p.tipo === 'perdida' ? 'Se perdió' : 'Se encontró' }}: {{ p.nombre || p.especie }}</strong>
          <span class="etiqueta" data-estado="pendiente">{{ p.reportes }} {{ p.reportes === 1 ? 'reporte' : 'reportes' }}</span>
        </header>
        <p>{{ p.descripcion }}</p>
        <small class="suave">{{ p.zona || 'Sin zona' }} · {{ fechaCorta(p.creado_en) }} · <NuxtLink :to="`/perdidas/${p.id}`">Ver aviso</NuxtLink></small>
        <label class="campo">
          Motivo (lo ve quien publicó)
          <input v-model="motivoPerdida[p.id]" maxlength="300" placeholder="Por ejemplo: no es un aviso de mascota" />
        </label>
        <div class="acciones">
          <button class="boton" type="button" @click="accion(`/admin/perdidas/${p.id}/moderar`, { ocultar: true, motivo: motivoPerdida[p.id] || null })">Ocultar</button>
          <button class="boton secundario" type="button" @click="accion(`/admin/perdidas/${p.id}/moderar`, { ocultar: false })">Está bien, mantener</button>
        </div>
      </article>
    </template>

    <template v-else-if="seccion === 'memoriales'">
      <p class="suave">Memoriales públicos de los últimos {{ datos.dias }} días. Si uno no corresponde, pasalo a privado: la familia lo sigue viendo.</p>
      <p v-if="!datos.memoriales.length" class="mensaje">No hay memoriales nuevos.</p>
      <article v-for="m in datos.memoriales" :key="m.mascota_id" class="tarjeta item">
        <header>
          <strong>{{ m.mascota?.nombre }}</strong>
          <small>{{ fechaCorta(m.creado_en) }} · {{ m.velas }} velas</small>
        </header>
        <p v-if="m.mensaje">{{ m.mensaje }}</p>
        <p v-else class="suave">Sin mensaje.</p>
        <div class="acciones">
          <button class="boton secundario" type="button" @click="accion(`/admin/memoriales/${m.mascota_id}/ocultar`)">Pasar a privado</button>
        </div>
      </article>
    </template>

    <template v-else>
      <p class="suave">Comentarios de los últimos {{ datos.dias }} días sobre lugares pet friendly. Si quitás el comentario, el voto de la persona se mantiene.</p>
      <p v-if="!datos.opiniones.length" class="mensaje">No hay comentarios nuevos.</p>
      <article v-for="o in datos.opiniones" :key="o.id" class="tarjeta item">
        <header>
          <NuxtLink v-if="o.lugar" :to="`/lugares/${o.lugar.id}`"><strong>{{ o.lugar.nombre }}</strong></NuxtLink>
          <small>{{ o.sigue ? 'Sigue aceptando mascotas' : 'Ya no acepta mascotas' }} · {{ fechaCorta(o.creado_en) }}</small>
        </header>
        <p>{{ o.comentario }}</p>
        <div class="acciones">
          <button class="boton secundario" type="button" @click="accion(`/admin/opiniones/${o.id}/quitar-comentario`)">Quitar comentario</button>
        </div>
      </article>
    </template>
  </main>
</template>

<style scoped>
.pestanias {
  display: flex;
  overflow-x: auto;
  gap: 0.25rem;
  border-bottom: 1px solid var(--borde);
}
.pestanias button {
  font: inherit;
  background: none;
  border: none;
  padding: 0.5rem 0.75rem;
  color: var(--texto-suave);
  cursor: pointer;
  white-space: nowrap;
  border-bottom: 2px solid transparent;
}
.pestanias button.activa {
  color: var(--accion);
  border-bottom-color: var(--accion);
  font-weight: 600;
}
.moderacion {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 0.75rem;
}
.moderacion h1 {
  margin: 0;
}
.item {
  display: grid;
  gap: 0.5rem;
}
.item p {
  margin: 0;
  white-space: pre-line;
}
header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.5rem 1rem;
  flex-wrap: wrap;
}
.item a {
  color: var(--accion);
}
header small,
.suave {
  color: var(--texto-suave);
  margin: 0;
}
.acciones {
  display: flex;
  flex-wrap: wrap;
  gap: 0.6rem;
}
</style>
