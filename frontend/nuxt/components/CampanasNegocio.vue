<script setup lang="ts">
const props = defineProps<{ prestadorId: string; puedeGestionar: boolean; puedeBorrar: boolean }>()
const emit = defineEmits<{ pendientes: [n: number] }>()

const api = useApi()
const { subirFotoCampana } = useArchivos()
const lista = ref<Campana[] | null>(null)
const error = ref('')
const editando = ref<'nuevo' | string | null>(null)
const abierta = ref<string | null>(null)
const aportes = ref<AporteCampana[]>([])
const guardando = ref(false)
const errorForm = ref('')
const subiendo = ref(false)
const base = computed(() => `/prestadores/${props.prestadorId}/campanas`)

const vacio = () => ({
  titulo: '',
  tipo: 'insumos',
  descripcion: '',
  necesita: '',
  meta_monto: '',
  recaudado_extra: '',
  alias_pago: '',
  titular_cuenta: '',
  link_pago: '',
  lugar: '',
  desde: fechaLocal(new Date()),
  hasta: '',
  estado: 'activa',
})
const b = reactive(vacio())

async function cargar() {
  error.value = ''
  try {
    lista.value = await api.get<Campana[]>(base.value)
    emit('pendientes', lista.value.reduce((t, c) => t + (c.por_confirmar ?? 0), 0))
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
    lista.value = []
  }
}

function editar(c?: Campana) {
  errorForm.value = ''
  Object.assign(b, vacio())
  if (c) {
    Object.assign(b, {
      titulo: c.titulo,
      tipo: c.tipo,
      descripcion: c.descripcion ?? '',
      necesita: c.necesita ?? '',
      meta_monto: c.meta_monto ? String(c.meta_monto) : '',
      recaudado_extra: c.recaudado_extra ? String(c.recaudado_extra) : '',
      alias_pago: c.alias_pago ?? '',
      titular_cuenta: c.titular_cuenta ?? '',
      link_pago: c.link_pago ?? '',
      lugar: c.lugar ?? '',
      desde: c.desde,
      hasta: c.hasta ?? '',
      estado: c.estado,
    })
  }
  editando.value = c ? c.id : 'nuevo'
}

async function guardar() {
  guardando.value = true
  errorForm.value = ''
  const datos = {
    ...b,
    meta_monto: leerNumero(b.meta_monto),
    recaudado_extra: leerNumero(b.recaudado_extra) ?? 0,
    hasta: b.hasta || null,
    desde: b.desde || null,
  }
  try {
    if (editando.value === 'nuevo') await api.post<Campana>(base.value, datos)
    else await api.put<Campana>(`${base.value}/${editando.value}`, datos)
    editando.value = null
    await cargar()
  } catch (e) {
    errorForm.value = e instanceof Error ? e.message : 'No se pudo guardar'
  } finally {
    guardando.value = false
  }
}

async function borrarCampana(c: Campana) {
  if (!confirm(`¿Borrar la campaña "${c.titulo}"?`)) return
  try {
    await api.pedir(`${base.value}/${c.id}`, { method: 'DELETE' })
    editando.value = null
    await cargar()
  } catch (e) {
    errorForm.value = e instanceof Error ? e.message : 'No se pudo borrar'
  }
}

async function abrir(c: Campana) {
  if (abierta.value === c.id) {
    abierta.value = null
    return
  }
  abierta.value = c.id
  aportes.value = []
  try {
    aportes.value = await api.get<AporteCampana[]>(`${base.value}/${c.id}/aportes`)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudieron cargar los aportes'
  }
}

async function confirmar(c: Campana, a: AporteCampana, estado: 'recibido' | 'no_recibido') {
  try {
    await api.post(`${base.value}/${c.id}/aportes/${a.id}`, { estado })
    a.estado = estado
    await cargar()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo guardar'
  }
}

async function subirFoto(c: Campana, ev: Event) {
  const input = ev.target as HTMLInputElement
  const archivo = input.files?.[0]
  input.value = ''
  if (!archivo) return
  subiendo.value = true
  error.value = ''
  try {
    await subirFotoCampana(archivo, props.prestadorId, c.id)
    await cargar()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo subir la foto'
  } finally {
    subiendo.value = false
  }
}

onMounted(cargar)
</script>

<template>
  <section class="formulario">
    <p class="mensaje">
      Las campañas activas aparecen en <NuxtLink to="/campanas">Campañas</NuxtLink> y en tu ficha. Vete no cobra: si pedís dinero, la gente
      transfiere directo a tu alias o link, avisa desde Vete y vos confirmás lo que llegó.
    </p>
    <button v-if="puedeGestionar && editando === null" class="boton" type="button" @click="editar()">Nueva campaña</button>
    <p v-if="error" class="mensaje error">{{ error }}</p>

    <form v-if="editando !== null" class="tarjeta formulario" @submit.prevent="guardar">
      <h3>{{ editando === 'nuevo' ? 'Nueva campaña' : 'Editar campaña' }}</h3>
      <div class="fila">
        <label class="campo">
          Título
          <input v-model="b.titulo" minlength="3" maxlength="90" required />
        </label>
        <label class="campo">
          Tipo
          <select v-model="b.tipo">
            <option v-for="(t, k) in TIPOS_CAMPANA" :key="k" :value="k">{{ t }}</option>
          </select>
        </label>
      </div>
      <label class="campo">
        Descripción
        <textarea v-model="b.descripcion" rows="3" maxlength="3000" />
      </label>
      <label class="campo">
        Qué se necesita (opcional)
        <textarea v-model="b.necesita" rows="2" maxlength="1000" placeholder="Ej.: alimento seco, mantas, voluntarios los sábados" />
      </label>
      <div class="fila">
        <label class="campo">
          Desde
          <input v-model="b.desde" type="date" />
        </label>
        <label class="campo">
          Hasta (opcional)
          <input v-model="b.hasta" type="date" :min="b.desde" />
        </label>
        <label class="campo">
          Lugar (opcional)
          <input v-model="b.lugar" maxlength="200" />
        </label>
      </div>
      <fieldset class="dinero">
        <legend>Dinero (opcional)</legend>
        <div class="fila">
          <label class="campo">
            Alias o CBU/CVU
            <input v-model="b.alias_pago" maxlength="22" />
          </label>
          <label class="campo">
            A nombre de
            <input v-model="b.titular_cuenta" maxlength="80" :required="!!b.alias_pago" />
          </label>
        </div>
        <label class="campo">
          Link de pago (Mercado Pago u otro, opcional)
          <input v-model="b.link_pago" type="url" maxlength="300" placeholder="https://" />
        </label>
        <div class="fila">
          <label class="campo">
            Meta en pesos
            <input v-model="b.meta_monto" inputmode="decimal" />
          </label>
          <label class="campo">
            Recaudado por fuera de Vete
            <input v-model="b.recaudado_extra" inputmode="decimal" />
          </label>
        </div>
      </fieldset>
      <label v-if="editando !== 'nuevo'" class="campo">
        Estado
        <select v-model="b.estado">
          <option v-for="(t, k) in ESTADOS_CAMPANA" :key="k" :value="k">{{ t }}</option>
        </select>
      </label>
      <p v-if="errorForm" class="mensaje error">{{ errorForm }}</p>
      <div class="fila">
        <button class="boton" type="submit" :disabled="guardando">{{ guardando ? 'Guardando…' : 'Guardar' }}</button>
        <button class="boton secundario" type="button" @click="editando = null">Cancelar</button>
        <button
          v-if="puedeBorrar && editando !== 'nuevo'"
          class="enlace peligro"
          type="button"
          @click="lista && borrarCampana(lista.find((x) => x.id === editando)!)"
        >
          Borrar
        </button>
      </div>
    </form>

    <p v-if="!lista" class="mensaje">Cargando…</p>
    <p v-else-if="!lista.length && editando === null" class="mensaje">Todavía no creaste campañas.</p>

    <article v-for="c in lista ?? []" :key="c.id" class="tarjeta campana">
      <button class="resumen" type="button" @click="abrir(c)">
        <img v-if="c.foto" :src="c.foto" alt="" />
        <span v-else class="icono" aria-hidden="true"><Icono :nombre="ICONO_CAMPANA[c.tipo]" /></span>
        <span class="texto">
          <strong>{{ c.titulo }}</strong>
          <small>
            {{ TIPOS_CAMPANA[c.tipo] }}<template v-if="c.hasta"> · hasta el {{ fechaCorta(c.hasta) }}</template>
            <template v-if="c.meta_monto"> · {{ formatoPrecio(c.recaudado) }} de {{ formatoPrecio(c.meta_monto) }}</template>
            · {{ c.aportes }} aporte{{ c.aportes === 1 ? '' : 's' }}
          </small>
        </span>
        <span class="etiquetas">
          <span class="etiqueta" :data-estado="c.estado === 'activa' && c.vigente ? 'aprobado' : 'pendiente'">
            {{ c.estado === 'activa' && !c.vigente ? 'Vencida' : ESTADOS_CAMPANA[c.estado] }}
          </span>
          <span v-if="c.por_confirmar" class="contador">{{ c.por_confirmar }} por confirmar</span>
        </span>
      </button>
      <div v-if="abierta === c.id" class="detalle">
        <div class="fila acciones">
          <button v-if="puedeGestionar" class="boton secundario" type="button" @click="editar(c)">Editar</button>
          <label v-if="puedeGestionar" class="enlace foto">
            {{ subiendo ? 'Subiendo…' : c.foto ? 'Cambiar foto' : 'Agregar foto' }}
            <input type="file" accept="image/jpeg,image/png,image/webp" hidden :disabled="subiendo" @change="subirFoto(c, $event)" />
          </label>
          <NuxtLink v-if="c.estado !== 'pausada'" :to="`/campanas/${c.id}`">Ver publicación</NuxtLink>
        </div>
        <h3>Aportes avisados</h3>
        <p v-if="!aportes.length" class="mensaje">Todavía nadie avisó un aporte.</p>
        <div v-for="a in aportes" :key="a.id" class="aporte">
          <span>
            <strong>{{ a.persona?.nombre || a.persona?.email }}</strong>
            <small>
              {{ fechaCorta(a.creado_en) }} · {{ a.tipo === 'dinero' ? formatoPrecio(a.monto) : a.tipo === 'insumos' ? 'Insumos' : 'Voluntariado' }}
              <template v-if="a.detalle"> · "{{ a.detalle }}"</template>
            </small>
            <small>{{ a.persona?.email }}<template v-if="a.persona?.telefono"> · {{ a.persona.telefono }}</template></small>
          </span>
          <span v-if="a.estado === 'avisado' && puedeGestionar" class="fila">
            <button class="boton" type="button" @click="confirmar(c, a, 'recibido')">Llegó</button>
            <button class="enlace" type="button" @click="confirmar(c, a, 'no_recibido')">No llegó</button>
          </span>
          <span v-else class="etiqueta" :data-estado="a.estado === 'recibido' ? 'aprobado' : a.estado === 'avisado' ? 'pendiente' : 'rechazado'">
            {{ ESTADOS_APORTE[a.estado] }}
          </span>
        </div>
      </div>
    </article>
  </section>
</template>

<style scoped>
.mensaje a {
  color: var(--accion);
}
h3 {
  margin: 0;
  font-size: 0.95rem;
}
.dinero {
  border: 1px solid var(--borde);
  border-radius: var(--radio-control);
  display: grid;
  gap: 0.5rem;
}
.campana {
  display: grid;
  gap: 0.75rem;
}
.resumen {
  display: grid;
  grid-template-columns: 56px 1fr auto;
  gap: 0.75rem;
  align-items: center;
  width: 100%;
  border: 0;
  background: none;
  padding: 0;
  text-align: left;
  color: inherit;
  font: inherit;
  cursor: pointer;
}
.resumen img,
.icono {
  width: 56px;
  height: 56px;
  object-fit: cover;
  border-radius: var(--radio-control);
  background: var(--acento-suave);
}
.icono {
  display: grid;
  place-items: center;
  font-size: 1.8rem;
}
.texto {
  display: grid;
}
.texto small,
.aporte small {
  display: block;
  color: var(--texto-suave);
}
.etiquetas {
  display: grid;
  gap: 0.25rem;
  justify-items: end;
}
.contador {
  font-size: 0.8rem;
  color: var(--aviso);
  font-weight: 600;
}
.detalle {
  display: grid;
  gap: 0.6rem;
  border-top: 1px solid var(--borde);
  padding-top: 0.75rem;
}
.acciones {
  align-items: center;
  flex-wrap: wrap;
}
.acciones a,
.foto {
  color: var(--accion);
  cursor: pointer;
}
.aporte {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 0.5rem;
  padding: 0.5rem 0;
  border-top: 1px solid var(--borde);
}
.peligro {
  color: var(--peligro);
}
</style>
