<script setup lang="ts">
const props = defineProps<{ base: string; puedeEscribir: boolean; puedeBorrar: boolean }>()

const api = useApi()
const { subirFotoContenido } = useArchivos()
const lista = ref<Contenido[] | null>(null)
const error = ref('')
const editando = ref<'nuevo' | string | null>(null)
const guardando = ref(false)
const errorForm = ref('')
const subiendo = ref(false)
const fotoActual = ref<string | null>(null)

const vacio = () => ({
  tipo: 'consejo' as Contenido['tipo'],
  tema: 'cuidados',
  especies: [] as string[],
  titulo: '',
  resumen: '',
  cuerpo: '',
  estado: 'borrador' as 'borrador' | 'publicado',
  lecciones: [] as LeccionPrograma[],
})
const b = reactive(vacio())
const ESTADOS: Record<string, string> = { borrador: 'Borrador', publicado: 'Publicado', oculto: 'Oculto por Vete' }

async function cargar() {
  error.value = ''
  try {
    lista.value = await api.get<Contenido[]>(props.base)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
    lista.value = []
  }
}

async function editar(c?: Contenido) {
  errorForm.value = ''
  Object.assign(b, vacio())
  fotoActual.value = null
  if (c) {
    try {
      const full = await api.get<Contenido>(`${props.base}/${c.id}`)
      Object.assign(b, {
        tipo: full.tipo,
        tema: full.tema,
        especies: [...full.especies],
        titulo: full.titulo,
        resumen: full.resumen ?? '',
        cuerpo: full.cuerpo ?? '',
        estado: full.estado === 'publicado' ? 'publicado' : 'borrador',
        lecciones: (full.lecciones ?? []).map((l) => ({ ...l })),
      })
      fotoActual.value = full.foto
    } catch (e) {
      error.value = e instanceof Error ? e.message : 'No se pudo abrir'
      return
    }
  }
  editando.value = c ? c.id : 'nuevo'
}

function agregarLeccion() {
  b.lecciones.push({ titulo: '', cuerpo: '', minutos: null })
}

function mover(i: number, d: number) {
  const j = i + d
  if (j < 0 || j >= b.lecciones.length) return
  const [l] = b.lecciones.splice(i, 1)
  b.lecciones.splice(j, 0, l!)
}

async function guardar(estado?: 'borrador' | 'publicado') {
  if (estado) b.estado = estado
  guardando.value = true
  errorForm.value = ''
  const datos = {
    ...b,
    lecciones: b.tipo === 'programa' ? b.lecciones.map((l) => ({ ...l, minutos: l.minutos || null })) : [],
  }
  try {
    const c = editando.value === 'nuevo' ? await api.post<Contenido>(props.base, datos) : await api.put<Contenido>(`${props.base}/${editando.value}`, datos)
    editando.value = c.id
    b.lecciones = (c.lecciones ?? []).map((l) => ({ ...l }))
    fotoActual.value = c.foto
    await cargar()
    errorForm.value = ''
  } catch (e) {
    errorForm.value = e instanceof Error ? e.message : 'No se pudo guardar'
  } finally {
    guardando.value = false
  }
}

async function subirFoto(ev: Event) {
  const input = ev.target as HTMLInputElement
  const archivo = input.files?.[0]
  input.value = ''
  if (!archivo || !editando.value || editando.value === 'nuevo') return
  subiendo.value = true
  errorForm.value = ''
  try {
    const c = await subirFotoContenido(archivo, `${props.base}/${editando.value}`)
    fotoActual.value = c.foto
    await cargar()
  } catch (e) {
    errorForm.value = e instanceof Error ? e.message : 'No se pudo subir la foto'
  } finally {
    subiendo.value = false
  }
}

async function borrarContenido() {
  if (!editando.value || editando.value === 'nuevo' || !confirm('¿Borrar este contenido?')) return
  try {
    await api.pedir(`${props.base}/${editando.value}`, { method: 'DELETE' })
    editando.value = null
    await cargar()
  } catch (e) {
    errorForm.value = e instanceof Error ? e.message : 'No se pudo borrar'
  }
}

onMounted(cargar)
</script>

<template>
  <section class="formulario">
    <button v-if="puedeEscribir && editando === null" class="boton" type="button" @click="editar()">Escribir contenido</button>
    <p v-if="error" class="mensaje error">{{ error }}</p>

    <form v-if="editando !== null" class="tarjeta formulario" @submit.prevent="guardar()">
      <div class="fila">
        <label class="campo">
          Tipo
          <select v-model="b.tipo" :disabled="editando !== 'nuevo'">
            <option v-for="(t, k) in TIPOS_CONTENIDO" :key="k" :value="k">{{ t }}</option>
          </select>
        </label>
        <label class="campo">
          Tema
          <select v-model="b.tema">
            <option v-for="(t, k) in TEMAS" :key="k" :value="k">{{ t }}</option>
          </select>
        </label>
      </div>
      <div class="especies">
        <span>Para:</span>
        <label v-for="(t, k) in ESPECIES" :key="k"><input v-model="b.especies" type="checkbox" :value="k" /> {{ t }}</label>
        <small>(si no marcás ninguna, es para todas)</small>
      </div>
      <label class="campo">
        Título
        <input v-model="b.titulo" minlength="3" maxlength="120" required />
      </label>
      <label class="campo">
        Resumen (se ve en la lista)
        <input v-model="b.resumen" maxlength="300" />
      </label>
      <label class="campo">
        {{ b.tipo === 'programa' ? 'Introducción' : 'Texto' }}
        <textarea v-model="b.cuerpo" :rows="b.tipo === 'programa' ? 3 : 10" maxlength="20000" />
        <small class="ayuda">Dejá una línea en blanco entre párrafos.</small>
      </label>

      <fieldset v-if="b.tipo === 'programa'" class="lecciones">
        <legend>Lecciones</legend>
        <div v-for="(l, i) in b.lecciones" :key="l.id ?? `n${i}`" class="leccion">
          <div class="fila">
            <strong>{{ i + 1 }}.</strong>
            <input v-model="l.titulo" maxlength="120" placeholder="Título de la lección" required />
            <input v-model.number="l.minutos" type="number" min="1" max="240" placeholder="min" class="minutos" />
          </div>
          <textarea v-model="l.cuerpo" rows="2" maxlength="5000" placeholder="Cómo se practica" />
          <span class="fila mover">
            <button class="enlace" type="button" :disabled="i === 0" @click="mover(i, -1)">↑ Subir</button>
            <button class="enlace" type="button" :disabled="i === b.lecciones.length - 1" @click="mover(i, 1)">↓ Bajar</button>
            <button class="enlace peligro" type="button" @click="b.lecciones.splice(i, 1)">Quitar</button>
          </span>
        </div>
        <button v-if="b.lecciones.length < 60" class="boton secundario" type="button" @click="agregarLeccion">Agregar lección</button>
      </fieldset>

      <div v-if="editando !== 'nuevo'" class="foto">
        <img v-if="fotoActual" :src="fotoActual" alt="" />
        <label class="enlace">
          {{ subiendo ? 'Subiendo…' : fotoActual ? 'Cambiar foto' : 'Agregar foto' }}
          <input type="file" accept="image/jpeg,image/png,image/webp" hidden :disabled="subiendo" @change="subirFoto" />
        </label>
      </div>
      <small v-else class="ayuda">La foto se agrega después de guardar.</small>

      <p class="ayuda">Lo que publiques se ve con tu nombre. No incluyas datos de pacientes ni de clientes.</p>
      <p v-if="errorForm" class="mensaje error">{{ errorForm }}</p>
      <div class="fila">
        <button class="boton" type="button" :disabled="guardando" @click="guardar('publicado')">
          {{ guardando ? 'Guardando…' : b.estado === 'publicado' ? 'Guardar' : 'Publicar' }}
        </button>
        <button class="boton secundario" type="button" :disabled="guardando" @click="guardar('borrador')">
          {{ b.estado === 'publicado' ? 'Pasar a borrador' : 'Guardar borrador' }}
        </button>
        <button class="enlace" type="button" @click="editando = null">Cerrar</button>
        <button v-if="puedeBorrar && editando !== 'nuevo'" class="enlace peligro" type="button" @click="borrarContenido">Borrar</button>
      </div>
    </form>

    <p v-if="!lista" class="mensaje">Cargando…</p>
    <p v-else-if="!lista.length && editando === null" class="mensaje">
      Todavía no hay contenidos. Podés escribir consejos, novedades o programas paso a paso, que se ven en Aprender.
    </p>
    <button
      v-for="c in lista ?? []"
      :key="c.id"
      class="tarjeta item"
      type="button"
      :disabled="!puedeEscribir"
      @click="editar(c)"
    >
      <span>
        <strong><Icono :nombre="ICONO_CONTENIDO[c.tipo]" /> {{ c.titulo }}</strong>
        <small>
          {{ TIPOS_CONTENIDO[c.tipo] }} · {{ TEMAS[c.tema] ?? c.tema }}
          <template v-if="c.tipo === 'programa'"> · {{ c.lecciones_total }} lecciones</template>
          <template v-if="c.publicado_en"> · {{ fechaCorta(c.publicado_en) }}</template>
        </small>
        <small v-if="c.estado === 'oculto' && c.oculto_motivo" class="oculto">Motivo: {{ c.oculto_motivo }}</small>
      </span>
      <span class="etiqueta" :data-estado="c.estado === 'publicado' ? 'aprobado' : c.estado === 'oculto' ? 'rechazado' : 'pendiente'">
        {{ ESTADOS[c.estado ?? ''] }}
      </span>
    </button>
  </section>
</template>

<style scoped>
.especies {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
  align-items: center;
}
.especies label {
  display: flex;
  gap: 0.3rem;
  align-items: center;
}
.especies small,
.ayuda {
  color: var(--texto-suave);
}
.lecciones {
  border: 1px solid var(--borde);
  border-radius: var(--radio-control);
  display: grid;
  gap: 0.75rem;
}
.leccion {
  display: grid;
  gap: 0.35rem;
  padding-bottom: 0.6rem;
  border-bottom: 1px solid var(--borde);
}
.leccion .fila {
  align-items: center;
}
.leccion input,
.leccion textarea {
  padding: 0.4rem 0.6rem;
  border: 1px solid var(--borde);
  border-radius: var(--radio-control);
  font: inherit;
  flex: 1;
}
.leccion .minutos {
  flex: 0 0 80px;
}
.mover {
  gap: 1rem;
  font-size: 0.85rem;
}
.foto {
  display: flex;
  gap: 0.75rem;
  align-items: center;
}
.foto img {
  width: 120px;
  height: 80px;
  object-fit: cover;
  border-radius: var(--radio-control);
}
.foto .enlace {
  color: var(--accion);
  cursor: pointer;
}
.item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  text-align: left;
  font: inherit;
  color: inherit;
  cursor: pointer;
  width: 100%;
}
.item small {
  display: block;
  color: var(--texto-suave);
}
.oculto {
  color: var(--peligro) !important;
}
.peligro {
  color: var(--peligro);
}
</style>
