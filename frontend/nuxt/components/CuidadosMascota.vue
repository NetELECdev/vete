<script setup lang="ts">
interface Cuidado extends PlanCuidado {
  id: string
  horarios: string[]
  cada_dias: number
  desde: string
  hasta: string | null
  avisar: boolean
}
interface Registro {
  id: string
  cuidado_id: string
  programado_para: string
  omitido: boolean
  quien: { nombre: string | null } | null
}
const props = defineProps<{ mascotaId: string; prefill?: PlanCuidado | null; prestadorId?: string | null }>()
const emit = defineEmits<{ usado: [] }>()
const api = useApi()
const soloLectura = computed(() => !!props.prestadorId)
const base = computed(() =>
  props.prestadorId ? `/prestadores/${props.prestadorId}/pacientes/${props.mascotaId}/cuidados` : `/mis-mascotas/${props.mascotaId}/cuidados`,
)
const datos = ref<{ cuidados: Cuidado[]; terminados: Cuidado[]; hoy: Toma[]; registros: Registro[] } | null>(null)
const error = ref('')
const editando = ref<Cuidado | 'nuevo' | null>(null)
const guardando = ref(false)
const hoy = fechaLocal(new Date())

const vacio = () => ({ tipo: 'medicacion', nombre: '', detalle: '', horarios: ['08:00'], cada_dias: 1, desde: hoy, hasta: '', avisar: true, receta_id: null as string | null })
const f = reactive(vacio())

function abrir(c: Cuidado | 'nuevo', base?: PlanCuidado | null) {
  Object.assign(f, vacio())
  const origen = c === 'nuevo' ? base : c
  if (origen) {
    Object.assign(f, {
      tipo: origen.tipo,
      nombre: origen.nombre,
      detalle: origen.detalle ?? '',
      horarios: origen.horarios?.length ? [...origen.horarios] : ['08:00'],
      cada_dias: origen.cada_dias ?? 1,
      desde: origen.desde ?? hoy,
      hasta: origen.hasta ?? '',
      avisar: origen.avisar ?? true,
      receta_id: origen.receta_id ?? null,
    })
  }
  editando.value = c
}

watch(
  () => props.prefill,
  (p) => {
    if (p) {
      abrir('nuevo', p)
      emit('usado')
    }
  },
  { immediate: true },
)

async function cargar() {
  try {
    datos.value = await api.get(base.value)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
  }
}

async function guardar() {
  guardando.value = true
  error.value = ''
  const cuerpo = {
    tipo: f.tipo,
    nombre: f.nombre.trim(),
    detalle: f.detalle.trim() || null,
    horarios: f.horarios.filter(Boolean),
    cada_dias: Number(f.cada_dias) || 1,
    desde: f.desde || null,
    hasta: f.hasta || null,
    avisar: f.avisar,
    receta_id: f.receta_id,
  }
  try {
    if (editando.value === 'nuevo') await api.post(base.value, cuerpo)
    else if (editando.value) await api.put(`${base.value}/${editando.value.id}`, cuerpo)
    editando.value = null
    await cargar()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo guardar'
  } finally {
    guardando.value = false
  }
}

async function terminar(c: Cuidado) {
  error.value = ''
  try {
    await api.pedir(`${base.value}/${c.id}`, { method: 'DELETE' })
    editando.value = null
    await cargar()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo terminar'
  }
}

function frecuencia(c: Cuidado) {
  const veces = c.horarios.length
  const cada = c.cada_dias === 1 ? 'todos los días' : `cada ${c.cada_dias} días`
  return `${veces === 1 ? 'una vez' : `${veces} veces`} ${cada} (${c.horarios.join(', ')})${c.hasta ? ` hasta el ${fechaCorta(c.hasta)}` : ''}`
}

const nombreDe = computed(() => Object.fromEntries((datos.value?.cuidados ?? []).concat(datos.value?.terminados ?? []).map((c) => [c.id, c.nombre])))
const historial = computed(() => (datos.value?.registros ?? []).slice(0, 30))

onMounted(cargar)
</script>

<template>
  <section class="formulario">
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-if="!datos" class="mensaje">Cargando…</p>
    <template v-else>
      <p v-if="soloLectura" class="mensaje">Los cuidados los arman y registran el tutor y las personas que él suma. Acá los ves como referencia.</p>
      <form v-if="editando && !soloLectura" class="tarjeta formulario" @submit.prevent="guardar">
        <h3>{{ editando === 'nuevo' ? 'Nuevo cuidado' : 'Editar cuidado' }}</h3>
        <div class="fila">
          <label class="campo">
            Tipo
            <select v-model="f.tipo">
              <option v-for="(t, k) in TIPOS_CUIDADO" :key="k" :value="k">{{ t }}</option>
            </select>
          </label>
          <label class="campo">
            Qué
            <input v-model="f.nombre" required minlength="2" maxlength="120" placeholder="Ej.: Amoxicilina, balanceado, cepillado" />
          </label>
        </div>
        <label class="campo">
          Detalle (dosis o cantidad)
          <input v-model="f.detalle" maxlength="300" placeholder="Ej.: 1 comprimido de 250 mg, 150 g" />
        </label>
        <div class="campo">
          Horarios
          <div class="horarios">
            <span v-for="(_, i) in f.horarios" :key="i" class="hora">
              <input v-model="f.horarios[i]" type="time" required :aria-label="`Horario ${i + 1}`" />
              <button v-if="f.horarios.length > 1" class="enlace" type="button" :aria-label="`Quitar horario ${i + 1}`" @click="f.horarios.splice(i, 1)">×</button>
            </span>
            <button v-if="f.horarios.length < 8" class="enlace" type="button" @click="f.horarios.push('20:00')">+ horario</button>
          </div>
        </div>
        <div class="fila">
          <label class="campo">
            Cada cuántos días
            <input v-model.number="f.cada_dias" type="number" min="1" max="365" required />
          </label>
          <label class="campo">
            Desde
            <input v-model="f.desde" type="date" required />
          </label>
          <label class="campo">
            Hasta (opcional)
            <input v-model="f.hasta" type="date" :min="f.desde" />
          </label>
        </div>
        <label class="chico">
          <input v-model="f.avisar" type="checkbox" />
          Mandarme un email a cada hora
        </label>
        <div class="acciones">
          <button class="boton" :disabled="guardando">{{ guardando ? 'Guardando…' : 'Guardar' }}</button>
          <button class="enlace" type="button" @click="editando = null">Cancelar</button>
          <button v-if="editando !== 'nuevo'" class="enlace peligro" type="button" @click="terminar(editando)">Terminar este cuidado</button>
        </div>
      </form>
      <button v-else-if="!soloLectura" class="boton secundario" type="button" @click="abrir('nuevo')">Agregar medicación, comida o higiene</button>

      <h3>Hoy</h3>
      <p v-if="!datos.hoy.length" class="mensaje">No hay nada programado para hoy.</p>
      <TomasHoy v-else :tomas="datos.hoy" :solo-lectura="soloLectura" @cambio="cargar" />

      <template v-if="datos.cuidados.length">
        <h3>Plan</h3>
        <article v-for="c in datos.cuidados" :key="c.id" class="tarjeta plan">
          <div>
            <strong><Icono :nombre="ICONO_CUIDADO[c.tipo]" /> {{ c.nombre }}</strong>{{ c.detalle ? ` · ${c.detalle}` : '' }}
            <small>{{ frecuencia(c) }}{{ c.avisar ? '' : ' · sin avisos' }}</small>
          </div>
          <button v-if="!soloLectura" class="enlace" type="button" @click="abrir(c)">Editar</button>
        </article>
      </template>

      <template v-if="historial.length">
        <h3>Últimos registros</h3>
        <ul class="historial">
          <li v-for="r in historial" :key="r.id">
            {{ fechaHora(r.programado_para) }} · {{ nombreDe[r.cuidado_id] ?? 'Cuidado' }} ·
            <span :class="{ salteada: r.omitido }">{{ r.omitido ? 'salteada' : 'hecha' }}</span>{{ r.quien?.nombre ? ` por ${r.quien.nombre}` : '' }}
          </li>
        </ul>
      </template>
    </template>
  </section>
</template>

<style scoped>
h3 {
  margin: 0.5rem 0 0;
  font-size: 1rem;
  color: var(--accion);
}
.horarios {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  align-items: center;
}
.hora {
  display: inline-flex;
  gap: 0.2rem;
  align-items: center;
}
.chico {
  font-size: 0.9rem;
  display: flex;
  gap: 0.4rem;
  align-items: center;
}
.acciones {
  display: flex;
  gap: 1rem;
  align-items: center;
  flex-wrap: wrap;
}
.peligro {
  color: var(--peligro);
}
.plan {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
}
.plan small {
  display: block;
  color: var(--texto-suave);
}
.historial {
  margin: 0;
  padding-left: 1.1rem;
  font-size: 0.9rem;
  color: var(--texto-suave);
}
.salteada {
  color: var(--peligro);
}
</style>
