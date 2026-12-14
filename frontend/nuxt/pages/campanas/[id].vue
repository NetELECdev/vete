<script setup lang="ts">
const route = useRoute()
const api = useApi()
const sesion = useSesion()
const c = ref<Campana | null>(null)
const error = ref('')
const conSesion = ref(false)
const abierto = ref(false)
const enviando = ref(false)
const errorForm = ref('')
const enviado = ref(false)
const copiado = ref(false)
const f = reactive({ tipo: 'dinero' as 'dinero' | 'insumos' | 'voluntariado', monto: '', detalle: '' })

useHead(() => ({ title: c.value ? `${c.value.titulo} · Vete` : 'Campaña · Vete' }))

const recibeDinero = computed(() => !!(c.value?.alias_pago || c.value?.link_pago))
const opciones = computed(() => {
  const o: { valor: 'dinero' | 'insumos' | 'voluntariado'; texto: string }[] = []
  if (recibeDinero.value) o.push({ valor: 'dinero', texto: 'Transferí dinero' })
  o.push({ valor: 'insumos', texto: 'Voy a llevar algo' }, { valor: 'voluntariado', texto: 'Quiero dar una mano' })
  return o
})

async function cargar() {
  const id = route.params.id
  if (!esUuid(id)) {
    error.value = 'No encontramos esa campaña'
    return
  }
  try {
    c.value = await api.get<Campana>(`/publico/campanas/${id}`)
    f.tipo = recibeDinero.value ? 'dinero' : c.value.tipo === 'voluntariado' ? 'voluntariado' : 'insumos'
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
  }
}

async function copiar() {
  if (!c.value?.alias_pago) return
  await navigator.clipboard?.writeText(c.value.alias_pago).catch(() => {})
  copiado.value = true
  setTimeout(() => (copiado.value = false), 2000)
}

async function enviar() {
  if (!c.value) return
  enviando.value = true
  errorForm.value = ''
  try {
    await api.post(`/campanas/${c.value.id}/aportes`, {
      tipo: f.tipo,
      monto: f.tipo === 'dinero' ? leerNumero(f.monto) : null,
      detalle: f.detalle.trim() || null,
    })
    enviado.value = true
    abierto.value = false
  } catch (e) {
    errorForm.value = e instanceof Error ? e.message : 'No se pudo enviar'
  } finally {
    enviando.value = false
  }
}

onMounted(() => {
  conSesion.value = !!sesion.leer()
  if (conSesion.value && route.query.avisar) abierto.value = true
  cargar()
})
</script>

<template>
  <main class="pagina">
    <NuxtLink to="/campanas" class="volver">← Todas las campañas</NuxtLink>
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-else-if="!c" class="mensaje">Cargando…</p>
    <template v-else>
      <p v-if="c.organiza?.es_prueba" class="tarjeta aviso-prueba">Campaña de prueba: es ficticia, no hace falta donar ni llevar nada.</p>
      <img v-if="c.foto" :src="c.foto" alt="" class="portada" />
      <h1><Icono :nombre="ICONO_CAMPANA[c.tipo]" /> {{ c.titulo }}</h1>
      <p class="resumen">
        {{ TIPOS_CAMPANA[c.tipo] }} · organiza <NuxtLink :to="`/p/${c.organiza?.id}`">{{ c.organiza?.nombre }}</NuxtLink>
        <template v-if="c.hasta"> · hasta el {{ fechaCorta(c.hasta) }}</template>
      </p>
      <p v-if="!c.vigente" class="mensaje">Esta campaña ya terminó. ¡Gracias a quienes ayudaron!</p>

      <div v-if="c.meta_monto" class="tarjeta meta">
        <strong>{{ formatoPrecio(c.recaudado) }} de {{ formatoPrecio(c.meta_monto) }}</strong>
        <span class="barra"><span :style="{ width: `${avanceCampana(c)}%` }" /></span>
        <small>Lo que el organizador confirmó que recibió.</small>
      </div>
      <small v-if="c.aportes" class="aportes">{{ c.aportes }} persona{{ c.aportes === 1 ? '' : 's' }} avisaron que ayudaron</small>

      <p v-if="c.descripcion" class="texto-largo">{{ c.descripcion }}</p>
      <template v-if="c.necesita">
        <h2>Qué se necesita</h2>
        <p class="texto-largo">{{ c.necesita }}</p>
      </template>
      <p v-if="c.lugar"><strong>Dónde:</strong> {{ c.lugar }}</p>

      <div v-if="c.vigente && recibeDinero" class="tarjeta pago">
        <h2>Para donar</h2>
        <p v-if="c.alias_pago">
          Alias/CBU: <strong>{{ c.alias_pago }}</strong>
          <button class="enlace" type="button" @click="copiar">{{ copiado ? 'Copiado' : 'Copiar' }}</button>
          <br />
          <small>A nombre de {{ c.titular_cuenta }}</small>
        </p>
        <a v-if="c.link_pago" class="boton secundario" :href="c.link_pago" target="_blank" rel="noopener noreferrer nofollow">Donar con link de pago</a>
        <small class="aviso">
          Vete no cobra ni maneja este dinero: va directo a la cuenta del organizador. Antes de transferir, revisá que el nombre coincida.
        </small>
      </div>

      <template v-if="c.vigente">
        <p v-if="enviado" class="mensaje ok">
          ¡Gracias! Le avisamos al organizador. Cuando lo confirme te llega un email y lo ves en <NuxtLink to="/inicio#aportes">Mi cuenta</NuxtLink>.
        </p>
        <NuxtLink v-else-if="!conSesion" class="boton" :to="{ path: '/ingresar', query: { volver: `/campanas/${c.id}?avisar=1` } }">
          Avisar que colaboré
        </NuxtLink>
        <button v-else-if="!abierto" class="boton" type="button" @click="abierto = true">Avisar que colaboré</button>
        <form v-else class="tarjeta formulario" @submit.prevent="enviar">
          <div class="opciones">
            <label v-for="o in opciones" :key="o.valor"><input v-model="f.tipo" type="radio" :value="o.valor" /> {{ o.texto }}</label>
          </div>
          <label v-if="f.tipo === 'dinero'" class="campo">
            Monto que transferiste
            <input v-model="f.monto" inputmode="decimal" required placeholder="Ej.: 5000" />
          </label>
          <label class="campo">
            {{ f.tipo === 'dinero' ? 'Mensaje (opcional)' : f.tipo === 'insumos' ? 'Qué vas a llevar y cuándo' : 'Cuándo podés y en qué' }}
            <textarea v-model="f.detalle" rows="2" maxlength="500" :required="f.tipo !== 'dinero'" />
          </label>
          <p class="mensaje">El organizador va a ver tu nombre y tu email.</p>
          <p v-if="errorForm" class="mensaje error">{{ errorForm }}</p>
          <div class="fila">
            <button class="boton" type="submit" :disabled="enviando">{{ enviando ? 'Enviando…' : 'Avisar' }}</button>
            <button class="boton secundario" type="button" @click="abierto = false">Cancelar</button>
          </div>
        </form>
      </template>
    </template>
  </main>
</template>

<style scoped>
.volver,
.resumen a,
.mensaje a {
  color: var(--accion);
}
.aviso-prueba {
  background: var(--chip-pendiente-bg);
  color: var(--chip-pendiente-texto);
}
.portada {
  width: 100%;
  max-height: 360px;
  object-fit: cover;
  border-radius: 12px;
}
.resumen {
  color: var(--texto-suave);
  margin-top: -0.5rem;
}
.meta {
  display: grid;
  gap: 0.35rem;
}
.meta small,
.aportes,
.aviso {
  color: var(--texto-suave);
}
.barra {
  display: block;
  height: 10px;
  border-radius: 999px;
  background: var(--borde);
  overflow: hidden;
}
.barra span {
  display: block;
  height: 100%;
  background: var(--acento);
}
.texto-largo {
  white-space: pre-line;
}
h2 {
  font-size: 1rem;
  margin: 0;
}
.pago {
  display: grid;
  gap: 0.5rem;
}
.pago .boton {
  justify-self: start;
}
.opciones {
  display: flex;
  flex-wrap: wrap;
  gap: 1rem;
}
.opciones label {
  display: flex;
  gap: 0.35rem;
  align-items: center;
}
</style>
