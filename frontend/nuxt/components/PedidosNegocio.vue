<script setup lang="ts">
interface Config {
  pedidos_online: boolean
  retiro_en_local: boolean
  envio_a_domicilio: boolean
  envio_costo: number
  envio_gratis_desde: number | null
  envio_zona: string | null
  pedido_minimo: number
}

const props = defineProps<{ prestadorId: string; esTitular: boolean; puedeGestionar: boolean; inicial: Config }>()
const emit = defineEmits<{ nuevos: [n: number]; config: [c: Config] }>()
const api = useApi()
const vista = ref<'activos' | 'cerrados'>('activos')
const lista = ref<Pedido[] | null>(null)
const error = ref('')
const motivos = reactive<Record<string, string>>({})
const cancelando = ref<string | null>(null)
const ocupado = ref<string | null>(null)
const medios = reactive<Record<string, string>>({})

const verConfig = ref(!props.inicial.pedidos_online && props.esTitular)
const conf = reactive({
  pedidos_online: props.inicial.pedidos_online,
  retiro_en_local: props.inicial.retiro_en_local,
  envio_a_domicilio: props.inicial.envio_a_domicilio,
  envio_costo: String(props.inicial.envio_costo ?? 0).replace('.', ','),
  envio_gratis_desde: props.inicial.envio_gratis_desde === null ? '' : String(props.inicial.envio_gratis_desde).replace('.', ','),
  envio_zona: props.inicial.envio_zona ?? '',
  pedido_minimo: String(props.inicial.pedido_minimo ?? 0).replace('.', ','),
})
const guardandoConf = ref(false)
const avisoConf = ref('')

const SIGUIENTE: Record<string, { estado: string; texto: string }> = {
  'nuevo:retiro': { estado: 'confirmado', texto: 'Confirmar' },
  'nuevo:envio': { estado: 'confirmado', texto: 'Confirmar' },
  'confirmado:retiro': { estado: 'listo', texto: 'Listo para retirar' },
  'confirmado:envio': { estado: 'enviado', texto: 'Despachado' },
  'listo:retiro': { estado: 'entregado', texto: 'Entregado' },
  'enviado:envio': { estado: 'entregado', texto: 'Entregado' },
}
const sePuedeCancelar = (p: Pedido) => ['nuevo', 'confirmado', 'listo'].includes(p.estado)

async function cargar() {
  lista.value = null
  error.value = ''
  try {
    lista.value = await api.get<Pedido[]>(`/prestadores/${props.prestadorId}/pedidos?vista=${vista.value}`)
    for (const p of lista.value) medios[p.id] ??= 'efectivo'
    if (vista.value === 'activos') emit('nuevos', lista.value.filter((p) => p.estado === 'nuevo').length)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudieron cargar'
  }
}

async function cambiar(p: Pedido, estado: string) {
  ocupado.value = p.id
  error.value = ''
  try {
    await api.post(`/prestadores/${props.prestadorId}/pedidos/${p.id}/estado`, {
      estado,
      motivo: estado === 'cancelado' ? motivos[p.id]?.trim() || null : null,
      medio_pago: medios[p.id] || 'efectivo',
    })
    cancelando.value = null
    await cargar()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cambiar'
  } finally {
    ocupado.value = null
  }
}

async function guardarConfig() {
  avisoConf.value = ''
  const costo = leerNumero(conf.envio_costo) ?? 0
  const gratis = leerNumero(conf.envio_gratis_desde)
  const minimo = leerNumero(conf.pedido_minimo) ?? 0
  if ([costo, gratis, minimo].some((n) => Number.isNaN(n))) {
    avisoConf.value = 'Revisá los montos'
    return
  }
  guardandoConf.value = true
  try {
    const c = await api.put<Config>(`/prestadores/${props.prestadorId}/pedidos-config`, {
      pedidos_online: conf.pedidos_online,
      retiro_en_local: conf.retiro_en_local,
      envio_a_domicilio: conf.envio_a_domicilio,
      envio_costo: costo,
      envio_gratis_desde: gratis || null,
      envio_zona: conf.envio_zona || null,
      pedido_minimo: minimo,
    })
    emit('config', c)
    avisoConf.value = c.pedidos_online ? 'Guardado: ya se pueden hacer pedidos desde tu ficha.' : 'Guardado: los pedidos online están apagados.'
  } catch (e) {
    avisoConf.value = e instanceof Error ? e.message : 'No se pudo guardar'
  } finally {
    guardandoConf.value = false
  }
}

watch(vista, cargar)
onMounted(cargar)
</script>

<template>
  <section class="formulario">
    <template v-if="esTitular">
      <button class="enlace" type="button" @click="verConfig = !verConfig">
        {{ verConfig ? 'Ocultar configuración' : 'Configurar pedidos y envíos' }}
      </button>
      <form v-if="verConfig" class="tarjeta formulario" @submit.prevent="guardarConfig">
        <label class="check">
          <input v-model="conf.pedidos_online" type="checkbox" />
          <strong>Tomar pedidos online desde mi ficha</strong>
        </label>
        <label class="check">
          <input v-model="conf.retiro_en_local" type="checkbox" />
          Retiro en el local
        </label>
        <label class="check">
          <input v-model="conf.envio_a_domicilio" type="checkbox" />
          Envío a domicilio
        </label>
        <template v-if="conf.envio_a_domicilio">
          <div class="fila">
            <label class="campo">
              Costo del envío ($)
              <input v-model="conf.envio_costo" inputmode="decimal" />
            </label>
            <label class="campo">
              Envío gratis desde ($)
              <input v-model="conf.envio_gratis_desde" inputmode="decimal" placeholder="Opcional" />
            </label>
          </div>
          <label class="campo">
            Zona de envío
            <input v-model="conf.envio_zona" maxlength="200" placeholder="Ej.: solo dentro de la ciudad" />
          </label>
        </template>
        <label class="campo">
          Pedido mínimo ($)
          <input v-model="conf.pedido_minimo" inputmode="decimal" />
        </label>
        <small class="nota">El cliente paga al retirar o al recibir. Vete no cobra ni intermedia el pago.</small>
        <p v-if="avisoConf" class="mensaje">{{ avisoConf }}</p>
        <button class="boton" :disabled="guardandoConf">{{ guardandoConf ? 'Guardando…' : 'Guardar' }}</button>
      </form>
    </template>
    <p v-else-if="!inicial.pedidos_online" class="mensaje">Los pedidos online están apagados. Los prende el titular.</p>

    <div class="vistas">
      <button :class="{ activa: vista === 'activos' }" type="button" @click="vista = 'activos'">En curso</button>
      <button :class="{ activa: vista === 'cerrados' }" type="button" @click="vista = 'cerrados'">Cerrados</button>
    </div>
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-if="!lista" class="mensaje">Cargando…</p>
    <p v-else-if="!lista.length" class="mensaje">
      {{ vista === 'activos' ? 'No hay pedidos en curso.' : 'Todavía no hay pedidos entregados ni cancelados.' }}
    </p>
    <article v-for="p in lista ?? []" :key="p.id" class="tarjeta pedido" :class="{ nuevo: p.estado === 'nuevo' }">
      <header>
        <span>
          <strong>#{{ p.numero }} · {{ p.cliente?.nombre || p.cliente?.email || 'Cliente' }}</strong>
          <small>{{ fechaHora(p.creado_en) }}</small>
        </span>
        <span class="etiqueta" :data-estado="p.estado === 'cancelado' ? 'rechazado' : p.estado === 'nuevo' ? 'pendiente' : 'aprobado'">
          {{ ESTADOS_PEDIDO[p.estado] ?? p.estado }}
        </span>
      </header>
      <p class="entrega">
        <strong>{{ p.entrega === 'retiro' ? 'Retira en el local' : `Envío a: ${p.direccion}` }}</strong>
        <template v-if="p.telefono || p.cliente?.telefono"> · Tel. {{ p.telefono || p.cliente?.telefono }}</template>
      </p>
      <p v-if="p.nota" class="nota-cliente">"{{ p.nota }}"</p>
      <ul>
        <li v-for="i in p.items" :key="i.id">
          {{ i.cantidad }} × {{ i.nombre }}<template v-if="i.marca"> ({{ i.marca }})</template>
          <span>{{ formatoPrecio(i.subtotal) }}</span>
        </li>
        <li v-if="p.descuento_cupon > 0">Cupón {{ p.cupon_codigo }} <span>− {{ formatoPrecio(p.descuento_cupon) }}</span></li>
        <li v-if="p.descuento_puntos > 0">{{ p.puntos_usados }} puntos canjeados <span>− {{ formatoPrecio(p.descuento_puntos) }}</span></li>
        <li v-if="p.envio_costo > 0">Envío <span>{{ formatoPrecio(p.envio_costo) }}</span></li>
        <li class="total">Total a cobrar <span>{{ formatoPrecio(p.total) }}</span></li>
      </ul>
      <small v-if="p.estado === 'entregado'" class="nota">Cobrado y registrado en la caja como comprobante interno.</small>
      <small v-if="p.estado === 'cancelado'" class="nota">
        Cancelado por {{ p.cancelado_por === 'cliente' ? 'el cliente' : 'el comercio' }}{{ p.motivo_cancelacion ? `: ${p.motivo_cancelacion}` : '' }}
      </small>
      <div v-if="puedeGestionar && (SIGUIENTE[`${p.estado}:${p.entrega}`] || sePuedeCancelar(p))" class="acciones">
        <select
          v-if="SIGUIENTE[`${p.estado}:${p.entrega}`]?.estado === 'entregado'"
          v-model="medios[p.id]"
          class="medio"
          aria-label="Medio de pago"
        >
          <option v-for="(t, k) in MEDIOS_PAGO" :key="k" :value="k">{{ t }}</option>
        </select>
        <button
          v-if="SIGUIENTE[`${p.estado}:${p.entrega}`]"
          class="boton"
          type="button"
          :disabled="ocupado === p.id"
          @click="cambiar(p, SIGUIENTE[`${p.estado}:${p.entrega}`]!.estado)"
        >
          {{ SIGUIENTE[`${p.estado}:${p.entrega}`]!.texto }}
        </button>
        <template v-if="sePuedeCancelar(p)">
          <button v-if="cancelando !== p.id" class="enlace cancelar" type="button" @click="cancelando = p.id">Cancelar</button>
          <span v-else class="confirmar-cancelar">
            <input v-model="motivos[p.id]" maxlength="300" placeholder="Motivo (le llega al cliente)" aria-label="Motivo" />
            <button class="enlace cancelar" type="button" :disabled="ocupado === p.id" @click="cambiar(p, 'cancelado')">Sí, cancelar</button>
          </span>
        </template>
      </div>
    </article>
  </section>
</template>

<style scoped>
.check {
  display: flex;
  gap: 0.5rem;
  align-items: center;
}
.nota {
  color: var(--texto-suave);
}
.vistas {
  display: inline-flex;
  border: 1px solid var(--borde);
  border-radius: 999px;
  overflow: hidden;
  align-self: start;
}
.vistas button {
  font: inherit;
  border: none;
  background: var(--superficie);
  color: var(--texto-suave);
  padding: 0.3rem 0.9rem;
  cursor: pointer;
}
.vistas button.activa {
  background: var(--accion);
  color: var(--bg);
  font-weight: 600;
}
.pedido {
  display: grid;
  gap: 0.4rem;
}
.pedido.nuevo {
  border-left: 4px solid var(--destacado);
}
.pedido header {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  align-items: start;
}
.pedido header small {
  display: block;
  color: var(--texto-suave);
}
.entrega,
.nota-cliente {
  margin: 0;
  font-size: 0.9rem;
}
.nota-cliente {
  font-style: italic;
}
ul {
  list-style: none;
  padding: 0;
  margin: 0;
  display: grid;
  gap: 0.15rem;
  font-size: 0.9rem;
}
li {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
}
.total {
  font-weight: 700;
}
.acciones {
  display: flex;
  gap: 0.75rem;
  align-items: center;
  flex-wrap: wrap;
}
.medio {
  font: inherit;
  padding: 0.4rem 0.5rem;
  border: 1px solid var(--borde);
  border-radius: var(--radio-control);
  background: var(--superficie);
  color: var(--texto);
}
.cancelar {
  color: var(--peligro);
}
.confirmar-cancelar {
  display: flex;
  gap: 0.5rem;
  align-items: center;
  flex-wrap: wrap;
}
.confirmar-cancelar input {
  font: inherit;
  padding: 0.35rem 0.5rem;
  border: 1px solid var(--borde);
  border-radius: var(--radio-control);
  background: var(--superficie);
  color: var(--texto);
}
</style>
