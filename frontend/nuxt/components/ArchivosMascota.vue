<script setup lang="ts">
const props = defineProps<{
  adjuntos: Adjunto[]
  mascotaId: string
  prestadorId?: string | null
  atenciones?: { id: string; fecha: string; motivo: string | null }[]
  puedeSubir?: boolean
}>()
const emit = defineEmits<{ cambio: [] }>()
const { adjuntar, borrarAdjunto } = useArchivos()
const archivo = ref<File | null>(null)
const d = reactive({ nombre: '', tipo: 'estudio', atencion: '' })
const subiendo = ref(false)
const error = ref('')
const entrada = ref<HTMLInputElement | null>(null)

function elegir(e: Event) {
  const f = (e.target as HTMLInputElement).files?.[0] ?? null
  archivo.value = f
  if (f && !d.nombre) d.nombre = f.name.replace(/\.[^.]+$/, '').slice(0, 120)
}

async function subir() {
  if (!archivo.value) return
  subiendo.value = true
  error.value = ''
  try {
    await adjuntar(archivo.value, {
      mascotaId: props.mascotaId,
      prestadorId: props.prestadorId,
      atencionId: d.atencion || null,
      nombre: d.nombre.trim() || 'Archivo',
      tipo: d.tipo,
    })
    archivo.value = null
    Object.assign(d, { nombre: '', atencion: '' })
    if (entrada.value) entrada.value.value = ''
    emit('cambio')
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo subir'
  } finally {
    subiendo.value = false
  }
}

async function borrar(a: Adjunto) {
  error.value = ''
  try {
    await borrarAdjunto(a.id, props.prestadorId)
    emit('cambio')
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo borrar'
  }
}

const tam = (b: number | null) => (!b ? '' : b < 1024 * 1024 ? `${Math.ceil(b / 1024)} KB` : `${(b / 1024 / 1024).toFixed(1).replace('.', ',')} MB`)
</script>

<template>
  <section class="formulario">
    <form v-if="puedeSubir" class="tarjeta formulario" @submit.prevent="subir">
      <label class="campo">
        Archivo (foto o PDF, hasta 10 MB)
        <input ref="entrada" type="file" accept="image/jpeg,image/png,image/webp,application/pdf" required @change="elegir" />
      </label>
      <div class="fila">
        <label class="campo">
          Nombre
          <input v-model="d.nombre" maxlength="120" placeholder="Ej.: Radiografía de cadera" />
        </label>
        <label class="campo">
          Tipo
          <select v-model="d.tipo">
            <option v-for="(t, k) in TIPOS_ADJUNTO" :key="k" :value="k">{{ t }}</option>
          </select>
        </label>
      </div>
      <label v-if="atenciones?.length" class="campo">
        De la atención (opcional)
        <select v-model="d.atencion">
          <option value="">Ninguna</option>
          <option v-for="a in atenciones" :key="a.id" :value="a.id">{{ fechaCorta(a.fecha) }}{{ a.motivo ? ` · ${a.motivo}` : '' }}</option>
        </select>
      </label>
      <button class="boton" :disabled="subiendo || !archivo">{{ subiendo ? 'Subiendo…' : 'Subir' }}</button>
    </form>
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-if="!adjuntos.length" class="mensaje">Todavía no hay archivos.</p>
    <ul v-else class="lista">
      <li v-for="a in adjuntos" :key="a.id" class="tarjeta">
        <span class="icono"><Icono :nombre="a.mime === 'application/pdf' ? 'file-text' : 'photo'" /></span>
        <div>
          <a v-if="a.url" :href="a.url" target="_blank" rel="noopener noreferrer">{{ a.nombre }}</a>
          <span v-else>{{ a.nombre }}</span>
          <small>{{ TIPOS_ADJUNTO[a.tipo] ?? a.tipo }} · {{ fechaCorta(a.creado_en) }}{{ a.bytes ? ` · ${tam(a.bytes)}` : '' }}</small>
        </div>
        <button v-if="a.mio" class="enlace" type="button" :aria-label="`Borrar ${a.nombre}`" @click="borrar(a)">borrar</button>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.lista {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  gap: 0.5rem;
}
.lista li {
  display: flex;
  gap: 0.75rem;
  align-items: center;
}
.lista li div {
  flex: 1;
  min-width: 0;
}
.lista a {
  color: var(--accion);
  font-weight: 600;
  word-break: break-word;
}
.lista small {
  display: block;
  color: var(--texto-suave);
}
.icono {
  font-size: 1.5rem;
}
</style>
