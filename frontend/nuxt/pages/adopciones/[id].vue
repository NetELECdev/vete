<script setup lang="ts">
const route = useRoute()
const api = useApi()
const sesion = useSesion()
const a = ref<Adopcion | null>(null)
const error = ref('')
const fotoActual = ref(0)
const conSesion = ref(false)
const abierto = ref(false)
const enviando = ref(false)
const errorForm = ref('')
const enviada = ref(false)
const f = reactive({ mensaje: '', vivienda: 'casa', patio: false, chicos: false, otras_mascotas: '', telefono: '', comparte_antecedentes: false })

useHead(() => ({ title: a.value ? `${a.value.nombre} en adopción · Vete` : 'Adopción · Vete' }))

async function cargar() {
  const id = route.params.id
  if (!esUuid(id)) {
    error.value = 'No encontramos esa publicación'
    return
  }
  try {
    a.value = await api.get<Adopcion>(`/publico/adopciones/${id}`)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
  }
}

async function enviar() {
  if (!a.value) return
  enviando.value = true
  errorForm.value = ''
  try {
    await api.post(`/adopciones/${a.value.id}/solicitar`, {
      ...f,
      otras_mascotas: f.otras_mascotas || null,
      telefono: f.telefono || null,
    })
    enviada.value = true
    abierto.value = false
  } catch (e) {
    errorForm.value = e instanceof Error ? e.message : 'No se pudo enviar'
  } finally {
    enviando.value = false
  }
}

onMounted(() => {
  conSesion.value = !!sesion.leer()
  if (conSesion.value && route.query.solicitar) abierto.value = true
  cargar()
})
</script>

<template>
  <main class="pagina">
    <NuxtLink to="/adopciones" class="volver">← Todas las mascotas en adopción</NuxtLink>
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-else-if="!a" class="mensaje">Cargando…</p>
    <template v-else>
      <p v-if="a.refugio?.es_prueba" class="tarjeta aviso-prueba">
        Publicación de prueba: este animal y este refugio son ficticios.
      </p>
      <div class="galeria">
        <img v-if="a.fotos.length" :src="a.fotos[fotoActual]" :alt="a.nombre" />
        <span v-else class="sin-foto" aria-hidden="true"><Icono :nombre="ICONO_ESPECIE[a.especie] ?? 'paw'" /></span>
        <div v-if="a.fotos.length > 1" class="miniaturas">
          <button
            v-for="(src, i) in a.fotos"
            :key="src"
            type="button"
            :class="{ activa: i === fotoActual }"
            :aria-label="`Foto ${i + 1}`"
            @click="fotoActual = i"
          >
            <img :src="src" alt="" />
          </button>
        </div>
      </div>

      <h1>{{ a.nombre }}</h1>
      <p class="resumen">{{ resumenAdopcion(a) }}</p>
      <p>
        <span v-if="a.estado !== 'disponible'" class="etiqueta" :data-estado="a.estado === 'adoptada' ? 'aprobado' : 'pendiente'">
          {{ ESTADOS_ADOPCION[a.estado] }}
        </span>
        <span v-if="a.castrada" class="chip">Castrado/a</span>
        <span v-if="a.vacunada" class="chip">Vacunado/a</span>
        <span v-if="a.desparasitada" class="chip">Desparasitado/a</span>
      </p>
      <p v-if="a.descripcion" class="texto-largo">{{ a.descripcion }}</p>
      <template v-if="a.requisitos">
        <h2>Lo que pide el refugio</h2>
        <p class="texto-largo">{{ a.requisitos }}</p>
      </template>

      <p v-if="a.refugio" class="tarjeta refugio">
        Está en <NuxtLink :to="`/p/${a.refugio.id}`">{{ a.refugio.nombre }}</NuxtLink>
        <template v-if="a.refugio.localidad"> · {{ a.refugio.localidad }}</template>
      </p>

      <p v-if="a.estado === 'adoptada'" class="mensaje ok">¡Ya encontró familia!</p>
      <p v-else-if="a.estado === 'reservada'" class="mensaje">El refugio ya está hablando con una familia. Si no avanza, vuelve a quedar disponible.</p>
      <template v-else>
        <p v-if="enviada" class="mensaje ok">
          Listo, le mandamos tu solicitud al refugio. Vas a recibir un email cuando te respondan y la podés seguir en
          <NuxtLink to="/inicio#adopciones">Mi cuenta</NuxtLink>.
        </p>
        <NuxtLink
          v-else-if="!conSesion"
          class="boton"
          :to="{ path: '/ingresar', query: { volver: `/adopciones/${a.id}?solicitar=1` } }"
        >
          Quiero adoptar
        </NuxtLink>
        <button v-else-if="!abierto" class="boton" type="button" @click="abierto = true">Quiero adoptar</button>
        <form v-else class="tarjeta formulario" @submit.prevent="enviar">
          <h2>Solicitud para adoptar a {{ a.nombre }}</h2>
          <label class="campo">
            Contale al refugio sobre vos y por qué querés adoptar
            <textarea v-model="f.mensaje" rows="4" minlength="10" maxlength="2000" required />
          </label>
          <div class="fila">
            <label class="campo">
              Vivís en
              <select v-model="f.vivienda">
                <option v-for="(t, k) in VIVIENDAS" :key="k" :value="k">{{ t }}</option>
              </select>
            </label>
            <label class="campo">
              Teléfono (opcional)
              <input v-model="f.telefono" type="tel" maxlength="30" autocomplete="tel" />
            </label>
          </div>
          <label class="check"><input v-model="f.patio" type="checkbox" /> Tengo patio o espacio al aire libre</label>
          <label class="check"><input v-model="f.chicos" type="checkbox" /> Hay chicos en casa</label>
          <label class="campo">
            Otras mascotas en casa (opcional)
            <input v-model="f.otras_mascotas" maxlength="300" placeholder="Ej.: una perra de 5 años, castrada" />
          </label>
          <label class="check">
            <input v-model="f.comparte_antecedentes" type="checkbox" />
            Compartir mis antecedentes en Vete con el refugio
          </label>
          <small class="ayuda">
            Las calificaciones que te dieron veterinarias y cuidadores, cuántas mascotas tenés y si tienen las vacunas al día, y los turnos
            cumplidos. No incluye la historia clínica. El refugio lo ve solo mientras tu solicitud esté abierta. Podés ver qué se muestra en
            <NuxtLink to="/inicio#antecedentes">Mi cuenta</NuxtLink>.
          </small>
          <p class="mensaje">El refugio va a ver tu nombre, tu email y lo que pongas acá.</p>
          <p v-if="errorForm" class="mensaje error">{{ errorForm }}</p>
          <div class="fila">
            <button class="boton" type="submit" :disabled="enviando">{{ enviando ? 'Enviando…' : 'Mandar solicitud' }}</button>
            <button class="boton secundario" type="button" @click="abierto = false">Cancelar</button>
          </div>
        </form>
      </template>
    </template>
  </main>
</template>

<style scoped>
.volver {
  color: var(--accion);
}
.aviso-prueba {
  background: var(--chip-pendiente-bg);
  color: var(--chip-pendiente-texto);
}
.galeria {
  display: grid;
  gap: 0.5rem;
}
.galeria > img,
.sin-foto {
  width: 100%;
  max-height: 420px;
  aspect-ratio: 4 / 3;
  object-fit: cover;
  border-radius: 12px;
  background: var(--acento-suave);
}
.sin-foto {
  display: grid;
  place-items: center;
  font-size: 5rem;
}
.miniaturas {
  display: flex;
  gap: 0.4rem;
  overflow-x: auto;
}
.miniaturas button {
  padding: 0;
  border: 2px solid transparent;
  border-radius: var(--radio-control);
  background: none;
  cursor: pointer;
}
.miniaturas button.activa {
  border-color: var(--acento);
}
.miniaturas img {
  width: 64px;
  height: 64px;
  object-fit: cover;
  border-radius: 6px;
  display: block;
}
.resumen {
  color: var(--texto-suave);
  margin-top: -0.5rem;
}
.chip {
  display: inline-block;
  margin: 0 0.35rem 0.35rem 0;
  padding: 0.15rem 0.6rem;
  border-radius: 999px;
  background: var(--acento-suave);
  color: var(--accion);
  font-size: 0.85rem;
}
.texto-largo {
  white-space: pre-line;
}
h2 {
  font-size: 1rem;
}
.refugio a {
  color: var(--accion);
  font-weight: 600;
}
.ayuda {
  color: var(--texto-suave);
}
.ayuda a {
  color: var(--accion);
}
.check {
  display: flex;
  gap: 0.5rem;
  align-items: center;
}
</style>
