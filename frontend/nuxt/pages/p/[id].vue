<script setup lang="ts">
const route = useRoute()
const api = useApi()

const prestador = ref<
  (PrestadorPublico & {
      email: string | null
      servicios: ServicioPublico[]
      turnos_online: boolean
      dias_maximos: number
      es_prueba: boolean
      cantidad_productos: number
      pedidos_online: boolean
      retiro_en_local: boolean
      envio_a_domicilio: boolean
      envio_costo: number
      envio_gratis_desde: number | null
      envio_zona: string | null
      pedido_minimo: number
      especies_aceptadas: string[]
      tamanos_aceptados: string[]
      a_domicilio: boolean
      zona_km: number | null
      puntos_activo: boolean
      puntos_por_mil: number
      valor_punto: number
      cupones: { codigo: string; descripcion: string | null; tipo: string; valor: number; minimo_compra: number; hasta: string | null }[]
    }) | null
>(null)
const mostrarReserva = ref(typeof route.query.inicio === 'string' || typeof route.query.servicio === 'string')
const error = ref('')
const aviso = ref('')
const sesion = useSesion()
const miRol = computed(() => sesion.yo.value?.prestadores.find((p) => p.id === prestador.value?.id)?.rol ?? null)

useHead(() => ({ title: prestador.value ? `${prestador.value.nombre} · Vete` : 'Vete' }))

onMounted(async () => {
  const id = route.params.id
  if (!esUuid(id)) {
    error.value = 'No encontramos ese lugar'
    return
  }
  try {
    prestador.value = await api.get(`/publico/prestadores/${id}`)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
  }
})

const telefonoLink = computed(() => {
  const t = prestador.value?.telefono?.replace(/[^\d+]/g, '')
  return t ? `tel:${t}` : null
})

const serviciosTurno = computed(() => (prestador.value?.servicios ?? []).filter((s) => (s.modalidad ?? 'turno') === 'turno'))
const serviciosEstadia = computed(() => (prestador.value?.servicios ?? []).filter((s) => s.modalidad === 'estadia'))
const daTurnos = computed(
  () => !!prestador.value && (serviciosTurno.value.length > 0 || (prestador.value.tipo !== 'petshop' && !serviciosEstadia.value.length)),
)
const mostrarEstadia = ref(typeof route.query.estadia === 'string')

const mapaLink = computed(() => {
  const p = prestador.value
  if (!p || p.lat === null || p.lng === null) return null
  return `https://www.openstreetmap.org/?mlat=${p.lat}&mlon=${p.lng}#map=17/${p.lat}/${p.lng}`
})

function pedirTurno() {
  if (prestador.value?.turnos_online && serviciosTurno.value.length) {
    mostrarReserva.value = true
    return
  }
  aviso.value = prestador.value?.telefono
    ? `Este lugar todavía no da turnos online. Llamalos al ${prestador.value.telefono}.`
    : 'Este lugar todavía no da turnos online.'
}
</script>

<template>
  <main class="pagina">
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-else-if="!prestador" class="mensaje">Cargando…</p>
    <template v-else>
      <div v-if="miRol" class="tarjeta mio">
        <span>Sos parte de este negocio ({{ ROLES_EQUIPO[miRol] ?? miRol }}). Así lo ven los tutores.</span>
        <NuxtLink class="boton" :to="`/negocio/${prestador.id}`">Ir a mi panel</NuxtLink>
      </div>
      <p v-if="prestador.es_prueba" class="tarjeta prueba">
        Comercio de prueba: es ficticio y sirve para probar Vete. No es un negocio real.
      </p>
      <h1>{{ prestador.nombre }}</h1>
      <p class="mensaje subtitulo">
        {{ TIPOS_PRESTADOR[prestador.tipo] ?? prestador.tipo }}
        <a v-if="prestador.resenas" href="#opiniones" class="nota-resenas">
          <Estrellas :valor="prestador.resenas.promedio" /> {{ String(prestador.resenas.promedio).replace('.', ',') }} ({{ prestador.resenas.cantidad }})
        </a>
      </p>
      <p v-if="prestador.responde_min != null" class="mensaje responde" title="Calculado con los mensajes, reservas, pedidos y solicitudes de los últimos 90 días">
        <Icono nombre="clock" /> {{ textoRespuesta(prestador.responde_min) }}
      </p>

      <section class="tarjeta datos">
        <p v-if="prestador.descripcion">{{ prestador.descripcion }}</p>
        <p v-if="prestador.direccion || prestador.localidad">
          {{ [prestador.direccion, prestador.localidad, prestador.provincia].filter(Boolean).join(', ') }}
        </p>
        <div class="acciones">
          <a v-if="telefonoLink" class="boton secundario" :href="telefonoLink">Llamar</a>
          <a v-if="mapaLink" class="boton secundario" :href="mapaLink" target="_blank" rel="noopener noreferrer">Cómo llegar</a>
          <button v-if="daTurnos" class="boton" type="button" @click="pedirTurno">Pedir turno</button>
          <button v-if="serviciosEstadia.length" class="boton" type="button" @click="mostrarEstadia = true">Reservar estadía</button>
        </div>
        <p v-if="aviso" class="mensaje">{{ aviso }}</p>
      </section>

      <section
        v-if="prestador.especies_aceptadas.length || prestador.tamanos_aceptados.length || prestador.a_domicilio"
        class="cuidador"
      >
        <span v-if="prestador.especies_aceptadas.length" class="chip">
          Recibe: {{ prestador.especies_aceptadas.map((e) => ESPECIES[e] ?? e).join(', ').toLowerCase() }}
        </span>
        <span v-if="prestador.tamanos_aceptados.length" class="chip">
          Tamaños: {{ prestador.tamanos_aceptados.map((t) => TAMANOS[t] ?? t).join(', ').toLowerCase() }}
        </span>
        <span v-if="prestador.a_domicilio" class="chip">
          A domicilio{{ prestador.zona_km ? ` hasta ${numeroAR(prestador.zona_km)} km` : '' }}
        </span>
      </section>

      <NuxtLink v-if="prestador.tipo === 'refugio'" class="tarjeta adoptar" :to="`/adopciones?refugio=${prestador.id}`">
        <Icono nombre="paw" /> Ver sus mascotas en adopción
      </NuxtLink>
      <NuxtLink v-if="prestador.tipo === 'refugio'" class="tarjeta adoptar" :to="`/campanas?de=${prestador.id}`">
        <Icono nombre="speakerphone" /> Ver sus campañas
      </NuxtLink>

      <ReservaEstadia
        v-if="mostrarEstadia && serviciosEstadia.length"
        :prestador-id="prestador.id"
        :nombre-negocio="prestador.nombre"
        :servicios="serviciosEstadia"
        :especies="prestador.especies_aceptadas"
      />

      <ReservaTurno
        v-if="mostrarReserva && prestador.turnos_online && serviciosTurno.length"
        :prestador-id="prestador.id"
        :nombre-negocio="prestador.nombre"
        :servicios="serviciosTurno"
        :dias-maximos="prestador.dias_maximos"
      />

      <section v-if="prestador.servicios.length">
        <h2>Servicios</h2>
        <ul class="servicios">
          <li v-for="s in prestador.servicios" :key="s.id" class="tarjeta">
            <div>
              <strong>{{ s.nombre }}</strong>
              <small v-if="s.descripcion">{{ s.descripcion }}</small>
            </div>
            <span>
              {{ formatoPrecio(s.precio) }}{{ s.precio !== null ? POR_UNIDAD[s.unidad_precio ?? 'servicio'] : '' }}
            </span>
          </li>
        </ul>
      </section>

      <section v-if="prestador.pedidos_online && (prestador.puntos_activo || prestador.cupones.length)" class="tarjeta promos">
        <p v-if="prestador.puntos_activo">
          <Icono nombre="star" /> Sumás {{ prestador.puntos_por_mil }} puntos cada $1.000 de compra. Cada punto vale {{ formatoPrecio(prestador.valor_punto) }} en tus próximos pedidos.
        </p>
        <p v-for="c in prestador.cupones" :key="c.codigo">
          <Icono nombre="tag" /> Cupón <strong>{{ c.codigo }}</strong>:
          {{ c.descripcion || (c.tipo === 'porcentaje' ? `${c.valor}% de descuento` : `${formatoPrecio(c.valor)} de descuento`) }}
          <template v-if="c.minimo_compra > 0"> · desde {{ formatoPrecio(c.minimo_compra) }}</template>
          <template v-if="c.hasta"> · hasta el {{ fechaCorta(c.hasta) }}</template>
        </p>
      </section>

      <ContenidosPublicos :prestador-id="prestador.id" />

      <ProductosPublicos
        v-if="prestador.cantidad_productos"
        :prestador-id="prestador.id"
        :prestador-nombre="prestador.nombre"
        :pedidos-online="prestador.pedidos_online"
      />

      <CarritoPedido
        v-if="prestador.pedidos_online"
        :prestador-id="prestador.id"
        :retiro="prestador.retiro_en_local"
        :envio="prestador.envio_a_domicilio"
        :envio-costo="prestador.envio_costo"
        :envio-gratis-desde="prestador.envio_gratis_desde"
        :envio-zona="prestador.envio_zona"
        :pedido-minimo="prestador.pedido_minimo"
        :direccion-local="prestador.direccion"
      />

      <ResenasPublicas id="opiniones" :prestador-id="prestador.id" :nombre="prestador.nombre" />
    </template>
  </main>
</template>

<style scoped>
.responde {
  margin: -0.5rem 0 1rem;
  color: var(--texto-suave);
}
.adoptar {
  display: block;
  color: var(--accion);
  font-weight: 600;
  text-decoration: none;
}
.cuidador {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
  margin-top: 0.75rem;
}
.chip {
  background: var(--chip-ok-bg);
  color: var(--chip-ok-texto);
  border-radius: 999px;
  padding: 0.15rem 0.7rem;
  font-size: 0.85rem;
}
.promos {
  display: grid;
  gap: 0.35rem;
  margin-top: 1rem;
  border-left: 4px solid var(--destacado);
}
.promos p {
  margin: 0;
}
.prueba {
  background: var(--chip-pendiente-bg);
  color: var(--chip-pendiente-texto);
  font-weight: 600;
  margin-bottom: 0.75rem;
}
.mio {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  flex-wrap: wrap;
  background: var(--chip-ok-bg);
  color: var(--chip-ok-texto);
  margin-bottom: 0.75rem;
}
.nota-resenas {
  margin-left: 0.5rem;
  color: var(--texto-suave);
  text-decoration: none;
  white-space: nowrap;
}
.subtitulo {
  color: var(--texto-suave);
  margin: -0.75rem 0 1rem;
}
.datos {
  display: grid;
  gap: 0.5rem;
}
.datos p {
  margin: 0;
}
.acciones {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin-top: 0.5rem;
}
h2 {
  font-size: 1rem;
  color: var(--texto-suave);
  margin: 1.5rem 0 0.5rem;
}
.servicios {
  list-style: none;
  padding: 0;
  margin: 0;
  display: grid;
  gap: 0.5rem;
}
.servicios li {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
}
.servicios small {
  display: block;
  color: var(--texto-suave);
}
</style>
