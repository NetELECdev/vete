<script setup lang="ts">
useHead({ title: 'Publicar aviso · Vete' })

interface MascotaCorta {
  id: string
  nombre: string
  especie: string
  mi_rol: string
}

const api = useApi()
const sesion = useSesion()
const route = useRoute()
const editarId = computed(() => (esUuid(route.query.editar) ? String(route.query.editar) : ''))

const hoy = new Date()
const hoyIso = `${hoy.getFullYear()}-${String(hoy.getMonth() + 1).padStart(2, '0')}-${String(hoy.getDate()).padStart(2, '0')}`

const f = reactive({
  tipo: (route.query.tipo === 'encontrada' ? 'encontrada' : 'perdida') as 'perdida' | 'encontrada',
  mascota_id: '',
  especie: 'perro',
  nombre: '',
  sexo: 'desconocido',
  tamano: '',
  color: '',
  descripcion: '',
  zona: '',
  ocurrido_el: hoyIso,
  telefono: '',
})
const punto = ref<{ lat: number; lng: number } | null>(null)
const mostrarTelefono = ref(false)
const mascotas = ref<MascotaCorta[]>([])
const listo = ref(false)
const conSesion = ref(false)
const guardando = ref(false)
const ubicando = ref(false)
const error = ref('')

function elegirMascota() {
  const m = mascotas.value.find((x) => x.id === f.mascota_id)
  if (!m) return
  f.especie = m.especie
  f.nombre = m.nombre
}

function miUbicacion() {
  if (!navigator.geolocation) {
    error.value = 'Este navegador no permite tomar la ubicación'
    return
  }
  ubicando.value = true
  navigator.geolocation.getCurrentPosition(
    (pos) => {
      ubicando.value = false
      punto.value = { lat: pos.coords.latitude, lng: pos.coords.longitude }
    },
    () => {
      ubicando.value = false
      error.value = 'No pudimos tomar tu ubicación. Marcá el lugar tocando el mapa'
    },
    { enableHighAccuracy: true, timeout: 10000 },
  )
}

async function guardar() {
  error.value = ''
  guardando.value = true
  try {
    const cuerpo = {
      tipo: f.tipo,
      mascota_id: f.tipo === 'perdida' && f.mascota_id ? f.mascota_id : null,
      especie: f.especie,
      nombre: f.nombre || null,
      sexo: f.sexo,
      tamano: f.tamano || null,
      color: f.color || null,
      descripcion: f.descripcion,
      zona: f.zona,
      lat: punto.value?.lat ?? null,
      lng: punto.value?.lng ?? null,
      ocurrido_el: f.ocurrido_el,
      telefono: mostrarTelefono.value ? f.telefono || null : null,
    }
    const r = editarId.value
      ? await api.put<AvisoPerdida>(`/perdidas/${editarId.value}`, cuerpo)
      : await api.post<AvisoPerdida>('/perdidas', cuerpo)
    await navigateTo(`/perdidas/${r.id}${editarId.value ? '' : '?nuevo=1'}`, { replace: true })
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo guardar'
  } finally {
    guardando.value = false
  }
}

onMounted(async () => {
  conSesion.value = !!sesion.leer()
  if (!conSesion.value) return
  try {
    const yo = sesion.yo.value ?? (await api.cargarYo())
    f.telefono = yo.usuario.telefono ?? ''
    mascotas.value = await api.get<MascotaCorta[]>('/mis-mascotas')
    if (editarId.value) {
      const mios = await api.get<MiAviso[]>('/mis-perdidas')
      const a = mios.find((x) => x.id === editarId.value)
      if (!a) throw new Error('No encontramos ese aviso entre los tuyos')
      Object.assign(f, {
        tipo: a.tipo,
        mascota_id: a.mascota_id ?? '',
        especie: a.especie,
        nombre: a.nombre ?? '',
        sexo: a.sexo,
        tamano: a.tamano ?? '',
        color: a.color ?? '',
        descripcion: a.descripcion,
        zona: a.zona,
        ocurrido_el: a.ocurrido_el,
        telefono: a.telefono ?? f.telefono,
      })
      mostrarTelefono.value = !!a.telefono
      punto.value = a.lat != null && a.lng != null ? { lat: a.lat, lng: a.lng } : null
    } else if (esUuid(route.query.mascota) && mascotas.value.some((m) => m.id === route.query.mascota)) {
      f.tipo = 'perdida'
      f.mascota_id = String(route.query.mascota)
      elegirMascota()
    }
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
  } finally {
    listo.value = true
  }
})
</script>

<template>
  <main class="pagina">
    <NuxtLink to="/perdidas" class="volver">← Perdidas y encontradas</NuxtLink>
    <h1>{{ editarId ? 'Editar aviso' : f.tipo === 'perdida' ? 'Se perdió mi mascota' : 'Encontré una mascota' }}</h1>

    <section v-if="!conSesion" class="tarjeta formulario">
      <p>Para publicar un aviso tenés que ingresar con tu cuenta. Así te pueden escribir y lo podés cerrar cuando aparezca.</p>
      <NuxtLink class="boton" :to="{ path: '/ingresar', query: { volver: route.fullPath } }">Ingresar</NuxtLink>
    </section>

    <p v-else-if="!listo" class="mensaje">Cargando…</p>

    <form v-else class="tarjeta formulario" @submit.prevent="guardar">
      <div v-if="!editarId" class="opciones">
        <label><input v-model="f.tipo" type="radio" value="perdida" /> Se perdió</label>
        <label><input v-model="f.tipo" type="radio" value="encontrada" /> La encontré</label>
      </div>

      <label v-if="f.tipo === 'perdida' && mascotas.length && !editarId" class="campo">
        ¿Es una de tus mascotas?
        <select v-model="f.mascota_id" @change="elegirMascota">
          <option value="">No, cargo los datos a mano</option>
          <option v-for="m in mascotas" :key="m.id" :value="m.id">{{ m.nombre }}</option>
        </select>
        <small v-if="f.mascota_id">Usamos su foto de perfil para el aviso. Después podés sumar más.</small>
      </label>

      <div class="fila">
        <label class="campo">
          Especie
          <select v-model="f.especie">
            <option v-for="(t, k) in ESPECIES" :key="k" :value="k">{{ t }}</option>
          </select>
        </label>
        <label class="campo">
          {{ f.tipo === 'perdida' ? 'Nombre' : 'Nombre (si tiene chapita)' }}
          <input v-model="f.nombre" maxlength="60" />
        </label>
      </div>
      <div class="fila">
        <label class="campo">
          Sexo
          <select v-model="f.sexo">
            <option value="desconocido">No sé</option>
            <option value="macho">Macho</option>
            <option value="hembra">Hembra</option>
          </select>
        </label>
        <label class="campo">
          Tamaño
          <select v-model="f.tamano">
            <option value="">Sin dato</option>
            <option v-for="(t, k) in TAMANOS_AVISO" :key="k" :value="k">{{ t }}</option>
          </select>
        </label>
      </div>
      <label class="campo">
        Color y señas
        <input v-model="f.color" maxlength="80" placeholder="Ej.: negro con una mancha blanca en el pecho" />
      </label>
      <label class="campo">
        Descripción
        <textarea
          v-model="f.descripcion"
          rows="4"
          maxlength="2000"
          required
          :placeholder="f.tipo === 'perdida' ? '¿Cómo se perdió? ¿Tenía collar? ¿Es miedoso/a? ¿Necesita alguna medicación?' : '¿Dónde la encontraste? ¿Cómo está? ¿Podés tenerla unos días?'"
        />
      </label>
      <div class="fila">
        <label class="campo">
          {{ f.tipo === 'perdida' ? 'Cuándo se perdió' : 'Cuándo la encontraste' }}
          <input v-model="f.ocurrido_el" type="date" :max="hoyIso" required />
        </label>
        <label class="campo">
          Zona o barrio
          <input v-model="f.zona" maxlength="120" required placeholder="Ej.: Centro, General Alvear" />
        </label>
      </div>

      <div class="campo">
        Lugar aproximado (opcional)
        <small>Tocá el mapa para marcarlo. Se guarda redondeado a unos 100 metros, no la dirección exacta.</small>
        <ClientOnly>
          <MapaPerdidas elegir :punto="punto" alto="260px" @elegir="punto = $event" />
        </ClientOnly>
        <div class="botones">
          <button class="boton secundario" type="button" :disabled="ubicando" @click="miUbicacion"><Icono nombre="map-pin" /> {{ ubicando ? 'Ubicando…' : 'Usar mi ubicación' }}</button>
          <button v-if="punto" class="enlace" type="button" @click="punto = null">Quitar el punto</button>
        </div>
      </div>

      <label class="check">
        <input v-model="mostrarTelefono" type="checkbox" />
        Mostrar un teléfono en el aviso para que me llamen o escriban por WhatsApp
      </label>
      <label v-if="mostrarTelefono" class="campo">
        Teléfono (se ve públicamente)
        <input v-model="f.telefono" type="tel" maxlength="30" placeholder="+54 9 2625 123456" required />
      </label>
      <p class="mensaje nota">Aunque no muestres un teléfono, quien tenga cuenta en Vete te puede escribir y te llega por email.</p>

      <p v-if="error" class="mensaje error">{{ error }}</p>
      <button class="boton" type="submit" :disabled="guardando">{{ guardando ? 'Guardando…' : editarId ? 'Guardar cambios' : 'Publicar aviso' }}</button>
      <p v-if="!editarId" class="mensaje nota">Después de publicarlo vas a poder sumar hasta 4 fotos.</p>
    </form>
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
.volver {
  display: inline-block;
  margin-bottom: 0.75rem;
  color: var(--accion);
}
.opciones {
  display: flex;
  gap: 1.5rem;
}
.campo small,
.nota {
  color: var(--texto-suave);
  font-size: 0.85rem;
}
.botones {
  display: flex;
  gap: 1rem;
  align-items: center;
}
.check {
  display: flex;
  gap: 0.5rem;
  align-items: flex-start;
  font-size: 0.9rem;
}
</style>
