<script setup lang="ts">
interface Producto {
  id: string
  nombre: string
  marca: string | null
  categoria: string
  especie: string | null
  etapa: string | null
  presentacion_kg: number | null
  proteina_pct: number | null
  grasa_pct: number | null
  descripcion: string | null
  precio: number
  precio_oferta: number | null
  oferta_hasta: string | null
  stock: number | null
  sku: string | null
  activo: boolean
}

interface Borrador {
  nombre: string
  marca: string
  categoria: string
  especie: string
  etapa: string
  presentacion_kg: string
  proteina_pct: string
  grasa_pct: string
  descripcion: string
  precio: string
  precio_oferta: string
  oferta_hasta: string
  controlar_stock: boolean
  stock: string
  sku: string
  activo: boolean
}

const props = defineProps<{ prestadorId: string; puedeEditar: boolean; puedeBorrar: boolean }>()
const api = useApi()
const lista = ref<Producto[] | null>(null)
const error = ref('')
const filtro = ref('')
const categoria = ref('')
const editando = ref<string | null>(null)
const guardando = ref(false)
const errorForm = ref('')
const confirmarBorrado = ref(false)

const vacio = (): Borrador => ({
  nombre: '',
  marca: '',
  categoria: 'alimento',
  especie: 'perro',
  etapa: '',
  presentacion_kg: '',
  proteina_pct: '',
  grasa_pct: '',
  descripcion: '',
  precio: '',
  precio_oferta: '',
  oferta_hasta: '',
  controlar_stock: true,
  stock: '0',
  sku: '',
  activo: true,
})
const b = reactive<Borrador>(vacio())

const texto = (n: number | null) => (n === null || n === undefined ? '' : String(n).replace('.', ','))

const visibles = computed(() => {
  const q = filtro.value.trim().toLowerCase()
  return (lista.value ?? []).filter(
    (p) =>
      (!categoria.value || p.categoria === categoria.value) &&
      (!q || `${p.nombre} ${p.marca ?? ''} ${p.sku ?? ''}`.toLowerCase().includes(q)),
  )
})

const sinStock = computed(() => (lista.value ?? []).filter((p) => p.activo && p.stock === 0).length)

async function cargar() {
  try {
    lista.value = await api.get<Producto[]>(`/prestadores/${props.prestadorId}/productos`)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudieron cargar'
  }
}

function abrir(p?: Producto) {
  errorForm.value = ''
  confirmarBorrado.value = false
  editando.value = p ? p.id : 'nuevo'
  Object.assign(
    b,
    p
      ? {
          nombre: p.nombre,
          marca: p.marca ?? '',
          categoria: p.categoria,
          especie: p.especie ?? '',
          etapa: p.etapa ?? '',
          presentacion_kg: texto(p.presentacion_kg),
          proteina_pct: texto(p.proteina_pct),
          grasa_pct: texto(p.grasa_pct),
          descripcion: p.descripcion ?? '',
          precio: texto(p.precio),
          precio_oferta: texto(p.precio_oferta),
          oferta_hasta: p.oferta_hasta ?? '',
          controlar_stock: p.stock !== null,
          stock: p.stock === null ? '0' : String(p.stock),
          sku: p.sku ?? '',
          activo: p.activo,
        }
      : vacio(),
  )
}

function cuerpo() {
  const nums = {
    precio: leerNumero(b.precio),
    precio_oferta: leerNumero(b.precio_oferta),
    presentacion_kg: leerNumero(b.presentacion_kg),
    proteina_pct: leerNumero(b.proteina_pct),
    grasa_pct: leerNumero(b.grasa_pct),
    stock: b.controlar_stock ? leerNumero(b.stock) : null,
  }
  for (const [k, v] of Object.entries(nums)) {
    if (Number.isNaN(v)) throw new Error(`Revisá el campo ${k.replace('_pct', '').replace('_', ' ')}`)
  }
  if (nums.precio === null) throw new Error('Falta el precio')
  if (nums.stock !== null && !Number.isInteger(nums.stock)) throw new Error('El stock tiene que ser un número entero')
  const esAlimento = b.categoria === 'alimento'
  return {
    nombre: b.nombre.trim(),
    marca: b.marca.trim() || null,
    categoria: b.categoria,
    especie: b.especie || null,
    etapa: b.etapa || null,
    presentacion_kg: nums.presentacion_kg,
    proteina_pct: esAlimento ? nums.proteina_pct : null,
    grasa_pct: esAlimento ? nums.grasa_pct : null,
    descripcion: b.descripcion.trim() || null,
    precio: nums.precio,
    precio_oferta: nums.precio_oferta,
    oferta_hasta: nums.precio_oferta !== null && b.oferta_hasta ? b.oferta_hasta : null,
    stock: nums.stock,
    sku: b.sku.trim() || null,
    activo: b.activo,
  }
}

async function guardar() {
  errorForm.value = ''
  let datos
  try {
    datos = cuerpo()
  } catch (e) {
    errorForm.value = e instanceof Error ? e.message : 'Revisá los datos'
    return
  }
  guardando.value = true
  const base = `/prestadores/${props.prestadorId}/productos`
  try {
    if (editando.value === 'nuevo') {
      lista.value = [await api.post<Producto>(base, datos), ...(lista.value ?? [])]
    } else {
      const p = await api.put<Producto>(`${base}/${editando.value}`, datos)
      lista.value = (lista.value ?? []).map((x) => (x.id === p.id ? p : x))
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
    await api.pedir(`/prestadores/${props.prestadorId}/productos/${editando.value}`, { method: 'DELETE' })
    lista.value = (lista.value ?? []).filter((x) => x.id !== editando.value)
    editando.value = null
  } catch (e) {
    errorForm.value = e instanceof Error ? e.message : 'No se pudo borrar'
  } finally {
    guardando.value = false
  }
}

async function sumarStock(p: Producto, delta: number) {
  if (p.stock === null) return
  const nuevo = Math.max(0, p.stock + delta)
  error.value = ''
  try {
    const r = await api.put<Producto>(`/prestadores/${props.prestadorId}/productos/${p.id}/stock`, { stock: nuevo })
    lista.value = (lista.value ?? []).map((x) => (x.id === r.id ? r : x))
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cambiar el stock'
  }
}

const ofertaVigente = (p: Producto) =>
  p.precio_oferta !== null && (!p.oferta_hasta || p.oferta_hasta >= fechaLocal(new Date()))

onMounted(cargar)
</script>

<template>
  <section class="formulario">
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-if="!lista" class="mensaje">Cargando…</p>
    <template v-else>
      <div class="barra-filtros">
        <input v-model="filtro" placeholder="Buscar por nombre, marca o código" aria-label="Buscar producto" />
        <select v-model="categoria" aria-label="Categoría">
          <option value="">Todas las categorías</option>
          <option v-for="(t, k) in CATEGORIAS_PRODUCTO" :key="k" :value="k">{{ t }}</option>
        </select>
      </div>
      <p class="mensaje resumen">
        {{ lista.length }} producto{{ lista.length === 1 ? '' : 's' }}
        <span v-if="sinStock" class="etiqueta" data-estado="pendiente">{{ sinStock }} sin stock</span>
      </p>
      <button v-if="puedeEditar && editando === null" class="boton" type="button" @click="abrir()">Agregar producto</button>

      <form v-if="editando !== null" class="tarjeta formulario" @submit.prevent="guardar">
        <strong>{{ editando === 'nuevo' ? 'Nuevo producto' : 'Editar producto' }}</strong>
        <label class="campo">
          Nombre
          <input v-model="b.nombre" required minlength="2" maxlength="120" placeholder="Ej.: Alimento perro adulto 15 kg" />
        </label>
        <div class="fila">
          <label class="campo">
            Categoría
            <select v-model="b.categoria">
              <option v-for="(t, k) in CATEGORIAS_PRODUCTO" :key="k" :value="k">{{ t }}</option>
            </select>
          </label>
          <label class="campo">
            Marca
            <input v-model="b.marca" maxlength="60" />
          </label>
        </div>
        <div class="fila">
          <label class="campo">
            Para
            <select v-model="b.especie">
              <option value="">Cualquier mascota</option>
              <option v-for="(t, k) in ESPECIES" :key="k" :value="k">{{ t }}</option>
            </select>
          </label>
          <label class="campo">
            Etapa
            <select v-model="b.etapa">
              <option value="">Sin indicar</option>
              <option v-for="(t, k) in ETAPAS_VIDA" :key="k" :value="k">{{ t }}</option>
            </select>
          </label>
        </div>
        <div class="fila">
          <label class="campo">
            Contenido (kg)
            <input v-model="b.presentacion_kg" inputmode="decimal" placeholder="Ej.: 7,5" />
          </label>
          <template v-if="b.categoria === 'alimento'">
            <label class="campo">
              Proteína (%)
              <input v-model="b.proteina_pct" inputmode="decimal" placeholder="Ej.: 24" />
            </label>
            <label class="campo">
              Grasa (%)
              <input v-model="b.grasa_pct" inputmode="decimal" placeholder="Ej.: 12" />
            </label>
          </template>
        </div>
        <small v-if="b.categoria === 'alimento'" class="nota">
          Con contenido, proteína y grasa el alimento aparece en el comparador público.
        </small>
        <div class="fila">
          <label class="campo">
            Precio ($)
            <input v-model="b.precio" inputmode="decimal" required />
          </label>
          <label class="campo">
            Precio de oferta ($)
            <input v-model="b.precio_oferta" inputmode="decimal" placeholder="Opcional" />
          </label>
          <label v-if="b.precio_oferta" class="campo">
            Oferta hasta
            <input v-model="b.oferta_hasta" type="date" />
          </label>
        </div>
        <div class="fila">
          <label class="check">
            <input v-model="b.controlar_stock" type="checkbox" />
            Controlar stock
          </label>
          <label v-if="b.controlar_stock" class="campo">
            Unidades
            <input v-model="b.stock" inputmode="numeric" />
          </label>
          <label class="campo">
            Código (opcional)
            <input v-model="b.sku" maxlength="40" />
          </label>
        </div>
        <label class="campo">
          Descripción (opcional)
          <input v-model="b.descripcion" maxlength="500" />
        </label>
        <label class="check">
          <input v-model="b.activo" type="checkbox" />
          Visible en la ficha pública
        </label>
        <p v-if="errorForm" class="mensaje error">{{ errorForm }}</p>
        <div class="acciones">
          <button class="boton" :disabled="guardando">{{ guardando ? 'Guardando…' : 'Guardar' }}</button>
          <button class="boton secundario" type="button" @click="editando = null">Cancelar</button>
        </div>
        <template v-if="puedeBorrar && editando !== 'nuevo'">
          <button v-if="!confirmarBorrado" class="enlace borrar" type="button" @click="confirmarBorrado = true">
            Borrar producto
          </button>
          <span v-else class="borrar">
            ¿Seguro? <button class="enlace" type="button" :disabled="guardando" @click="borrar">Sí, borrar</button>
          </span>
        </template>
      </form>

      <p v-if="!lista.length && editando === null" class="mensaje">
        Todavía no cargaste productos. Son los que la gente ve en tu ficha y en el comparador de alimentos.
      </p>
      <p v-else-if="!visibles.length && lista.length" class="mensaje">Ningún producto coincide con la búsqueda.</p>

      <ul class="lista">
        <li v-for="p in visibles" :key="p.id" class="tarjeta producto" :class="{ pausado: !p.activo }">
          <button class="datos" type="button" :disabled="!puedeEditar" @click="abrir(p)">
            <strong>{{ p.nombre }}</strong>
            <small>
              {{ [CATEGORIAS_PRODUCTO[p.categoria], p.marca, p.especie ? ESPECIES[p.especie] : null, p.sku].filter(Boolean).join(' · ') }}
              <template v-if="!p.activo"> · oculto</template>
            </small>
          </button>
          <span class="precio">
            <template v-if="ofertaVigente(p)">
              <s>{{ formatoPrecio(p.precio) }}</s> {{ formatoPrecio(p.precio_oferta) }}
            </template>
            <template v-else>{{ formatoPrecio(p.precio) }}</template>
          </span>
          <span class="stock">
            <template v-if="p.stock === null"><small>Sin control</small></template>
            <template v-else>
              <button v-if="puedeEditar" class="mini" type="button" aria-label="Restar uno" @click="sumarStock(p, -1)">−</button>
              <strong :class="{ cero: p.stock === 0 }">{{ p.stock }}</strong>
              <button v-if="puedeEditar" class="mini" type="button" aria-label="Sumar uno" @click="sumarStock(p, 1)">+</button>
            </template>
          </span>
        </li>
      </ul>
    </template>
  </section>
</template>

<style scoped>
.barra-filtros {
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
}
.barra-filtros input,
.barra-filtros select {
  font: inherit;
  padding: 0.45rem 0.6rem;
  border: 1px solid var(--borde);
  border-radius: var(--radio-control);
  background: var(--superficie);
  color: var(--texto);
}
.barra-filtros input {
  flex: 1 1 14rem;
}
.resumen {
  display: flex;
  gap: 0.5rem;
  align-items: center;
  margin: 0;
}
.lista {
  list-style: none;
  padding: 0;
  margin: 0;
  display: grid;
  gap: 0.5rem;
}
.producto {
  display: grid;
  grid-template-columns: 1fr auto auto;
  gap: 0.75rem;
  align-items: center;
}
.producto.pausado {
  opacity: 0.6;
}
.datos {
  font: inherit;
  color: inherit;
  background: none;
  border: none;
  padding: 0;
  text-align: left;
  cursor: pointer;
}
.datos:disabled {
  cursor: default;
}
.datos small {
  display: block;
  color: var(--texto-suave);
}
.precio {
  white-space: nowrap;
}
.precio s {
  color: var(--texto-suave);
  font-size: 0.85rem;
}
.stock {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  min-width: 5.5rem;
  justify-content: flex-end;
}
.stock small {
  color: var(--texto-suave);
}
.cero {
  color: var(--peligro);
}
.mini {
  font: inherit;
  width: 1.8rem;
  height: 1.8rem;
  border-radius: 50%;
  border: 1px solid var(--borde);
  background: var(--superficie);
  color: var(--texto);
  cursor: pointer;
}
.check {
  display: flex;
  gap: 0.5rem;
  align-items: center;
  font-size: 0.9rem;
}
.nota {
  color: var(--texto-suave);
}
.acciones {
  display: flex;
  gap: 0.5rem;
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
@media (max-width: 520px) {
  .producto {
    grid-template-columns: 1fr auto;
  }
  .stock {
    grid-column: 1 / -1;
    justify-content: flex-start;
  }
}
</style>
