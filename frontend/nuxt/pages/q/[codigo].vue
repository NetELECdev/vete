<script setup lang="ts">
useHead({ title: 'Chapita · Vete', meta: [{ name: 'robots', content: 'noindex' }] })

const route = useRoute()
const api = useApi()
const codigo = String(route.params.codigo).toUpperCase()

const datos = ref<PlacaPublica | null>(null)
const error = ref('')
const f = reactive({ nombre: '', telefono: '', mensaje: '' })
const ubicacion = ref<{ lat: number; lng: number } | null>(null)
const ubicando = ref(false)
const enviando = ref(false)
const enviado = ref(false)
const errorEnvio = ref('')

function compartirUbicacion() {
  if (ubicacion.value) {
    ubicacion.value = null
    return
  }
  if (!navigator.geolocation) {
    errorEnvio.value = 'Este navegador no permite tomar la ubicación'
    return
  }
  ubicando.value = true
  navigator.geolocation.getCurrentPosition(
    (pos) => {
      ubicando.value = false
      ubicacion.value = { lat: pos.coords.latitude, lng: pos.coords.longitude }
    },
    () => {
      ubicando.value = false
      errorEnvio.value = 'No pudimos tomar tu ubicación. Podés contar dónde estás en el mensaje'
    },
    { enableHighAccuracy: true, timeout: 10000 },
  )
}

async function avisar() {
  errorEnvio.value = ''
  enviando.value = true
  try {
    await api.post(`/publico/placa/${codigo}/encontre`, {
      nombre: f.nombre || null,
      telefono: f.telefono || null,
      mensaje: f.mensaje,
      lat: ubicacion.value?.lat ?? null,
      lng: ubicacion.value?.lng ?? null,
    })
    enviado.value = true
  } catch (e) {
    errorEnvio.value = e instanceof Error ? e.message : 'No se pudo enviar'
  } finally {
    enviando.value = false
  }
}

onMounted(async () => {
  try {
    datos.value = await api.get<PlacaPublica>(`/publico/placa/${encodeURIComponent(codigo)}`)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
  }
})
</script>

<template>
  <main class="pagina">
    <p v-if="error" class="tarjeta">{{ error }}. Si encontraste una mascota, podés publicarla en <NuxtLink to="/perdidas/publicar?tipo=encontrada">Perdidas y encontradas</NuxtLink>.</p>
    <p v-else-if="!datos" class="mensaje">Cargando…</p>

    <template v-else>
      <header class="cabecera">
        <img v-if="datos.mascota.foto" :src="datos.mascota.foto" alt="" class="foto" />
        <span v-else class="foto sin" aria-hidden="true"><Icono :nombre="ICONO_ESPECIE[datos.mascota.especie] ?? 'paw'" /></span>
        <h1>¡Hola! Soy {{ datos.mascota.nombre }}</h1>
        <p class="mensaje suave">
          {{ ESPECIES[datos.mascota.especie] }}{{ datos.mascota.raza ? ` · ${datos.mascota.raza}` : '' }}{{
            datos.mascota.sexo !== 'desconocido' ? ` · ${datos.mascota.sexo === 'macho' ? 'Macho' : 'Hembra'}` : ''
          }}{{ datos.mascota.color ? ` · ${datos.mascota.color}` : '' }}
        </p>
      </header>

      <p v-if="datos.perdida_id" class="tarjeta alerta">
        <Icono nombre="search" /> Mi familia me está buscando. <NuxtLink :to="`/perdidas/${datos.perdida_id}`">Ver el aviso</NuxtLink>
      </p>
      <p v-if="datos.mensaje" class="tarjeta mensaje-tutor">“{{ datos.mensaje }}”</p>
      <div v-if="datos.salud.length" class="tarjeta salud">
        <strong>Tené en cuenta</strong>
        <ul>
          <li v-for="s in datos.salud" :key="s">{{ s }}</li>
        </ul>
      </div>

      <div v-if="datos.telefono" class="botones">
        <a class="boton" :href="`tel:${datos.telefono}`"><Icono nombre="phone" /> Llamar a mi familia</a>
        <a class="boton secundario" :href="linkWhatsapp(datos.telefono, `Hola, encontré a ${datos.mascota.nombre} (escaneé su chapita de Vete).`)" target="_blank" rel="noopener">
          WhatsApp
        </a>
      </div>

      <section class="tarjeta formulario">
        <h2>Avisale a mi familia</h2>
        <p v-if="enviado" class="mensaje ok">¡Gracias! Ya les llegó tu aviso por email. Si podés, quedate cerca o esperá su llamado.</p>
        <form v-else class="formulario" @submit.prevent="avisar">
          <label class="campo">
            Mensaje
            <textarea v-model="f.mensaje" rows="3" maxlength="1000" required placeholder="Ej.: Lo encontré en la plaza San Martín, está bien y lo tengo conmigo." />
          </label>
          <div class="fila">
            <label class="campo">
              Tu nombre (opcional)
              <input v-model="f.nombre" maxlength="80" autocomplete="given-name" />
            </label>
            <label class="campo">
              Tu teléfono (recomendado)
              <input v-model="f.telefono" type="tel" maxlength="30" autocomplete="tel" />
            </label>
          </div>
          <button class="boton secundario" type="button" :disabled="ubicando" @click="compartirUbicacion">
            <Icono nombre="map-pin" /> {{ ubicando ? 'Ubicando…' : ubicacion ? '✓ Ubicación lista (tocá para quitarla)' : 'Compartir dónde estoy' }}
          </button>
          <p v-if="errorEnvio" class="mensaje error">{{ errorEnvio }}</p>
          <button class="boton" type="submit" :disabled="enviando">{{ enviando ? 'Enviando…' : 'Enviar aviso' }}</button>
          <small class="suave">No hace falta tener cuenta. Tus datos solo los recibe la familia de {{ datos.mascota.nombre }}.</small>
        </form>
      </section>
    </template>
  </main>
</template>

<style scoped>
.formulario {
  grid-template-columns: minmax(0, 1fr);
}
.fila {
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
}
.campo input,
.campo select,
.campo textarea {
  min-width: 0;
  width: 100%;
  box-sizing: border-box;
}
.cabecera {
  display: grid;
  justify-items: center;
  text-align: center;
  gap: 0.4rem;
  margin-bottom: 1rem;
}
.cabecera h1 {
  margin: 0.5rem 0 0;
}
.foto {
  width: 140px;
  height: 140px;
  border-radius: 50%;
  object-fit: cover;
  border: 4px solid var(--destacado);
}
.sin {
  display: grid;
  place-items: center;
  font-size: 4rem;
  background: var(--acento-suave);
}
.suave {
  color: var(--texto-suave);
}
.tarjeta {
  margin-bottom: 0.75rem;
}
.tarjeta a {
  color: var(--accion);
}
.alerta {
  border-left: 4px solid var(--peligro);
  font-weight: 600;
}
.mensaje-tutor {
  font-style: italic;
  white-space: pre-line;
}
.salud {
  border-left: 4px solid var(--destacado);
}
.salud ul {
  margin: 0.4rem 0 0;
  padding-left: 1.2rem;
}
.botones {
  display: grid;
  grid-template-columns: 2fr 1fr;
  gap: 0.5rem;
  margin-bottom: 0.75rem;
}
section h2 {
  margin: 0;
  font-size: 1.1rem;
}
</style>
