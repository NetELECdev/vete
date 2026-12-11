<script setup lang="ts">
interface Cupon {
  id: string
  codigo: string
  descripcion: string | null
  tipo: 'porcentaje' | 'monto'
  valor: number
  minimo_compra: number
  desde: string | null
  hasta: string | null
  usos_maximos: number | null
  usos_por_cliente: number
  publico: boolean
  activo: boolean
  usos: number
}

interface ConfigPuntos {
  puntos_activo: boolean
  puntos_por_mil: number
  valor_punto: number
  puntos_minimo_canje: number
}

const props = defineProps<{ prestadorId: string; esTitular: boolean; inicial: ConfigPuntos; pedidosOnline: boolean }>()
const emit = defineEmits<{ config: [c: ConfigPuntos] }>()
const api = useApi()
const lista = ref<Cupon[] | null>(null)
const error = ref('')
const editando = ref<string | null>(null)
const guardando = ref(false)
const errorForm = ref('')
const confirmarBorrado = ref(false)

const vacio = () => ({
  codigo: '',
  descripcion: '',
  tipo: 'porcentaje' as 'porcentaje' | 'monto',
  valor: '',
  minimo_compra: '',
  desde: '',
  hasta: '',
  usos_maximos: '',
  usos_por_cliente: '1',
  publico: false,
  activo: true,
})
const b = reactive(vacio())

const pts = reactive({
  puntos_activo: props.inicial.puntos_activo,
  puntos_por_mil: String(props.inicial.puntos_por_mil ?? 10),
  valor_punto: String(props.inicial.valor_punto ?? 10).replace('.', ','),
  puntos_minimo_canje: String(props.inicial.puntos_minimo_canje ?? 100),
})
const guardandoPts = ref(false)
const avisoPts = ref('')
const ejemplo = computed(() => {
  const porMil = Number(pts.puntos_por_mil) || 0
  const valor = leerNumero(pts.valor_punto) || 0
  const puntos = Math.floor(50 * porMil)
  return { puntos, pesos: puntos * valor, pct: porMil * valor / 10 }
})

async function cargar() {
  try {
    lista.value = await api.get<Cupon[]>(`/prestadores/${props.prestadorId}/cupones`)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudieron cargar'
  }
}

function abrir(c?: Cupon) {
  errorForm.value = ''
  confirmarBorrado.value = false
  editando.value = c ? c.id : 'nuevo'
  Object.assign(
    b,
    c
      ? {
          codigo: c.codigo,
          descripcion: c.descripcion ?? '',
          tipo: c.tipo,
          valor: String(c.valor).replace('.', ','),
          minimo_compra: c.minimo_compra ? String(c.minimo_compra).replace('.', ',') : '',
          desde: c.desde ?? '',
          hasta: c.hasta ?? '',
          usos_maximos: c.usos_maximos === null ? '' : String(c.usos_maximos),
          usos_por_cliente: String(c.usos_por_cliente),
          publico: c.publico,
          activo: c.activo,
        }
      : vacio(),
  )
}

async function guardar() {
  errorForm.value = ''
  const valor = leerNumero(b.valor)
  const minimo = leerNumero(b.minimo_compra) ?? 0
  const maximos = leerNumero(b.usos_maximos)
  const porCliente = leerNumero(b.usos_por_cliente) ?? 1
  if (valor === null || [valor, minimo, maximos, porCliente].some((n) => Number.isNaN(n))) {
    errorForm.value = 'Revisá los números'
    return
  }
  guardando.value = true
  const cuerpo = {
    codigo: b.codigo,
    descripcion: b.descripcion || null,
    tipo: b.tipo,
    valor,
    minimo_compra: minimo,
    desde: b.desde || null,
    hasta: b.hasta || null,
    usos_maximos: maximos,
    usos_por_cliente: porCliente,
    publico: b.publico,
    activo: b.activo,
  }
  const base = `/prestadores/${props.prestadorId}/cupones`
  try {
    if (editando.value === 'nuevo') lista.value = [await api.post<Cupon>(base, cuerpo), ...(lista.value ?? [])]
    else {
      const c = await api.put<Cupon>(`${base}/${editando.value}`, cuerpo)
      lista.value = (lista.value ?? []).map((x) => (x.id === c.id ? c : x))
    }
    editando.value = null
  } catch (e) {
    errorForm.value = e instanceof Error ? e.message : 'No se pudo guardar'
  } finally {
    guardando.value = false
  }
}

async function borrar() {
  if (!editando.value || editando.value === 'nuevo') return
  guardando.value = true
  try {
    await api.pedir(`/prestadores/${props.prestadorId}/cupones/${editando.value}`, { method: 'DELETE' })
    lista.value = (lista.value ?? []).filter((x) => x.id !== editando.value)
    editando.value = null
  } catch (e) {
    errorForm.value = e instanceof Error ? e.message : 'No se pudo borrar'
  } finally {
    guardando.value = false
  }
}

async function guardarPuntos() {
  avisoPts.value = ''
  const valor = leerNumero(pts.valor_punto)
  if (valor === null || Number.isNaN(valor)) {
    avisoPts.value = 'Revisá el valor del punto'
    return
  }
  guardandoPts.value = true
  try {
    const c = await api.put<ConfigPuntos>(`/prestadores/${props.prestadorId}/puntos-config`, {
      puntos_activo: pts.puntos_activo,
      puntos_por_mil: Number(pts.puntos_por_mil),
      valor_punto: valor,
      puntos_minimo_canje: Number(pts.puntos_minimo_canje),
    })
    emit('config', c)
    avisoPts.value = 'Guardado'
  } catch (e) {
    avisoPts.value = e instanceof Error ? e.message : 'No se pudo guardar'
  } finally {
    guardandoPts.value = false
  }
}

const textoCupon = (c: Cupon) =>
  `${c.tipo === 'porcentaje' ? `${c.valor}%` : formatoPrecio(c.valor)} de descuento` +
  (c.minimo_compra > 0 ? ` desde ${formatoPrecio(c.minimo_compra)}` : '')

const estadoCupon = (c: Cupon) => {
  const hoy = fechaLocal(new Date())
  if (!c.activo) return 'Pausado'
  if (c.hasta && c.hasta < hoy) return 'Vencido'
  if (c.desde && c.desde > hoy) return 'Programado'
  if (c.usos_maximos !== null && c.usos >= c.usos_maximos) return 'Agotado'
  return 'Vigente'
}

onMounted(cargar)
</script>

<template>
  <section class="formulario">
    <p v-if="!pedidosOnline" class="mensaje">
      Los cupones y puntos se usan en los pedidos online. Prendelos en la pestaña Pedidos.
    </p>

    <h3>Programa de puntos</h3>
    <form v-if="esTitular" class="tarjeta formulario" @submit.prevent="guardarPuntos">
      <label class="check">
        <input v-model="pts.puntos_activo" type="checkbox" />
        <strong>Dar puntos a mis clientes</strong>
      </label>
      <div class="fila">
        <label class="campo">
          Puntos por cada $1.000
          <input v-model="pts.puntos_por_mil" type="number" min="1" max="1000" />
        </label>
        <label class="campo">
          Cada punto vale ($)
          <input v-model="pts.valor_punto" inputmode="decimal" />
        </label>
        <label class="campo">
          Canje mínimo (puntos)
          <input v-model="pts.puntos_minimo_canje" type="number" min="1" />
        </label>
      </div>
      <small class="nota">
        Ejemplo: una compra de $50.000 suma {{ ejemplo.puntos }} puntos, que valen {{ formatoPrecio(ejemplo.pesos) }}
        ({{ numeroAR(ejemplo.pct) }}% de devolución). Los puntos se suman cuando marcás el pedido como entregado.
      </small>
      <p v-if="avisoPts" class="mensaje">{{ avisoPts }}</p>
      <button class="boton" :disabled="guardandoPts">{{ guardandoPts ? 'Guardando…' : 'Guardar' }}</button>
    </form>
    <p v-else class="mensaje">
      {{ inicial.puntos_activo ? `Activo: ${inicial.puntos_por_mil} puntos cada $1.000.` : 'El programa de puntos está apagado.' }}
      Lo cambia el titular.
    </p>

    <h3>Cupones</h3>
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-if="!lista" class="mensaje">Cargando…</p>
    <template v-else>
      <button v-if="esTitular && editando === null" class="boton" type="button" @click="abrir()">Crear cupón</button>
      <form v-if="editando !== null" class="tarjeta formulario" @submit.prevent="guardar">
        <div class="fila">
          <label class="campo">
            Código
            <input v-model="b.codigo" required maxlength="20" placeholder="Ej.: VERANO10" class="mayus" />
          </label>
          <label class="campo">
            Tipo
            <select v-model="b.tipo">
              <option value="porcentaje">Porcentaje</option>
              <option value="monto">Monto fijo</option>
            </select>
          </label>
          <label class="campo">
            {{ b.tipo === 'porcentaje' ? 'Descuento (%)' : 'Descuento ($)' }}
            <input v-model="b.valor" inputmode="decimal" required />
          </label>
        </div>
        <label class="campo">
          Descripción (la ve el cliente)
          <input v-model="b.descripcion" maxlength="200" />
        </label>
        <div class="fila">
          <label class="campo">
            Compra mínima ($)
            <input v-model="b.minimo_compra" inputmode="decimal" placeholder="Sin mínimo" />
          </label>
          <label class="campo">
            Desde
            <input v-model="b.desde" type="date" />
          </label>
          <label class="campo">
            Hasta
            <input v-model="b.hasta" type="date" />
          </label>
        </div>
        <div class="fila">
          <label class="campo">
            Usos en total
            <input v-model="b.usos_maximos" inputmode="numeric" placeholder="Sin límite" />
          </label>
          <label class="campo">
            Usos por cliente
            <input v-model="b.usos_por_cliente" inputmode="numeric" />
          </label>
        </div>
        <label class="check">
          <input v-model="b.publico" type="checkbox" />
          Mostrarlo en mi ficha pública
        </label>
        <label class="check">
          <input v-model="b.activo" type="checkbox" />
          Activo
        </label>
        <p v-if="errorForm" class="mensaje error">{{ errorForm }}</p>
        <div class="acciones">
          <button class="boton" :disabled="guardando">{{ guardando ? 'Guardando…' : 'Guardar' }}</button>
          <button class="boton secundario" type="button" @click="editando = null">Cancelar</button>
        </div>
        <template v-if="editando !== 'nuevo'">
          <button v-if="!confirmarBorrado" class="enlace borrar" type="button" @click="confirmarBorrado = true">Borrar cupón</button>
          <span v-else class="borrar">
            ¿Seguro? <button class="enlace" type="button" :disabled="guardando" @click="borrar">Sí, borrar</button>
          </span>
        </template>
      </form>
      <p v-if="!lista.length && editando === null" class="mensaje">Todavía no creaste cupones.</p>
      <button
        v-for="c in lista"
        v-show="editando !== c.id"
        :key="c.id"
        class="tarjeta cupon"
        type="button"
        :disabled="!esTitular"
        @click="abrir(c)"
      >
        <span>
          <strong>{{ c.codigo }}</strong>
          <small>{{ textoCupon(c) }}{{ c.hasta ? ` · hasta ${fechaCorta(c.hasta)}` : '' }}{{ c.publico ? ' · en la ficha' : '' }}</small>
        </span>
        <span class="lado">
          <span class="etiqueta" :data-estado="estadoCupon(c) === 'Vigente' ? 'aprobado' : 'pendiente'">{{ estadoCupon(c) }}</span>
          <small>{{ c.usos }} uso{{ c.usos === 1 ? '' : 's' }}{{ c.usos_maximos ? ` de ${c.usos_maximos}` : '' }}</small>
        </span>
      </button>
    </template>
  </section>
</template>

<style scoped>
h3 {
  font-size: 1rem;
  color: var(--accion);
  margin: 0.75rem 0 0;
}
.check {
  display: flex;
  gap: 0.5rem;
  align-items: center;
}
.nota {
  color: var(--texto-suave);
}
.mayus {
  text-transform: uppercase;
}
.acciones {
  display: flex;
  gap: 0.5rem;
}
.cupon {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  font: inherit;
  color: inherit;
  text-align: left;
  cursor: pointer;
  width: 100%;
}
.cupon:disabled {
  cursor: default;
}
.cupon small {
  display: block;
  color: var(--texto-suave);
}
.lado {
  display: grid;
  justify-items: end;
  gap: 0.2rem;
}
.borrar {
  justify-self: start;
  color: var(--peligro);
  font-size: 0.9rem;
}
.borrar .enlace,
.enlace.borrar {
  color: var(--peligro);
}
</style>
