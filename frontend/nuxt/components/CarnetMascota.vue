<script setup lang="ts">
const props = defineProps<{ mascotaId: string; nombreMascota: string; miRol: string }>()

const api = useApi()
const carnet = ref<Carnet | null>(null)
const links = ref<CarnetLink[]>([])
const error = ref('')
const nuevo = reactive({ etiqueta: '', dias: 7, incluir_contacto: false })
const creando = ref(false)
const recien = ref<{ url: string; vence_en: string } | null>(null)
const copiado = ref(false)
const puedeCompartir = computed(() => ['titular', 'familiar'].includes(props.miRol))

async function cargar() {
  error.value = ''
  try {
    const [c, l] = await Promise.all([
      api.get<Carnet>(`/mis-mascotas/${props.mascotaId}/carnet`),
      api.get<CarnetLink[]>(`/mis-mascotas/${props.mascotaId}/carnet/links`),
    ])
    carnet.value = c
    links.value = l
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
  }
}

async function crear() {
  creando.value = true
  error.value = ''
  copiado.value = false
  try {
    const r = await api.post<{ id: string; token: string; vence_en: string }>(`/mis-mascotas/${props.mascotaId}/carnet/links`, {
      etiqueta: nuevo.etiqueta || null,
      dias: nuevo.dias,
      incluir_contacto: nuevo.incluir_contacto,
    })
    recien.value = { url: `${location.origin}/carnet/${r.token}`, vence_en: r.vence_en }
    nuevo.etiqueta = ''
    links.value = await api.get<CarnetLink[]>(`/mis-mascotas/${props.mascotaId}/carnet/links`)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo crear el link'
  } finally {
    creando.value = false
  }
}

async function copiar() {
  if (!recien.value) return
  await navigator.clipboard?.writeText(recien.value.url).catch(() => {})
  copiado.value = true
}

async function compartir() {
  if (!recien.value) return
  const texto = `Carnet sanitario de ${props.nombreMascota}`
  if (navigator.share) await navigator.share({ title: texto, url: recien.value.url }).catch(() => {})
  else await copiar()
}

async function anular(id: string) {
  try {
    links.value = await api.pedir<CarnetLink[]>(`/mis-mascotas/${props.mascotaId}/carnet/links/${id}`, { method: 'DELETE' })
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo anular'
  }
}

function imprimir() {
  window.print()
}

onMounted(cargar)
</script>

<template>
  <section class="formulario">
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-if="!carnet && !error" class="mensaje">Cargando…</p>

    <template v-if="carnet">
      <div class="botones">
        <button class="boton" type="button" @click="imprimir"><Icono nombre="printer" /> Imprimir o guardar PDF</button>
      </div>
      <p class="mensaje nota">En la ventana de impresión elegí "Guardar como PDF" para tener el archivo.</p>
      <CarnetVista :carnet="carnet" />
    </template>

    <div v-if="puedeCompartir" class="tarjeta formulario">
      <h3>Compartir con un link</h3>
      <p class="mensaje nota">
        Sirve para una guardería, un viaje o una veterinaria nueva. Quien tenga el link ve este carnet, siempre actualizado, hasta que venza o lo anules.
        No ve la historia clínica ni las recetas.
      </p>
      <div class="fila">
        <label class="campo">
          Para quién (opcional)
          <input v-model="nuevo.etiqueta" maxlength="60" placeholder="Ej.: Guardería, viaje a Chile" />
        </label>
        <label class="campo">
          Vence en
          <select v-model.number="nuevo.dias">
            <option :value="1">1 día</option>
            <option :value="7">7 días</option>
            <option :value="30">30 días</option>
            <option :value="365">1 año</option>
          </select>
        </label>
      </div>
      <label class="check">
        <input v-model="nuevo.incluir_contacto" type="checkbox" />
        Incluir el nombre y el teléfono del titular
      </label>
      <button class="boton" type="button" :disabled="creando" @click="crear">{{ creando ? 'Creando…' : 'Crear link' }}</button>

      <div v-if="recien" class="tarjeta recien">
        <strong>Link listo</strong>
        <input :value="recien.url" readonly aria-label="Link del carnet" @focus="($event.target as HTMLInputElement).select()" />
        <small>Vence el {{ fechaCorta(recien.vence_en) }}. Copialo ahora: por seguridad no lo volvemos a mostrar.</small>
        <div class="botones">
          <button class="boton" type="button" @click="compartir">Compartir</button>
          <button class="boton secundario" type="button" @click="copiar">{{ copiado ? '✓ Copiado' : 'Copiar' }}</button>
          <a class="boton secundario" :href="`https://wa.me/?text=${encodeURIComponent(`Carnet sanitario de ${nombreMascota}: ${recien.url}`)}`" target="_blank" rel="noopener">WhatsApp</a>
        </div>
      </div>

      <h3 v-if="links.length">Links creados</h3>
      <div v-for="l in links" :key="l.id" class="link" :class="{ inactivo: !l.activo }">
        <span>
          <strong>{{ l.etiqueta ?? 'Sin nombre' }}</strong>
          <small>
            {{ l.revocado_en ? 'Anulado' : l.activo ? `Vence el ${fechaCorta(l.vence_en)}` : 'Vencido' }} ·
            {{ l.vistas }} {{ l.vistas === 1 ? 'vista' : 'vistas' }}{{ l.incluir_contacto ? ' · con contacto' : '' }}
            <template v-if="l.creador?.nombre"> · creó {{ l.creador.nombre }}</template>
          </small>
        </span>
        <button v-if="l.activo" class="enlace" type="button" @click="anular(l.id)">Anular</button>
      </div>
    </div>
  </section>
</template>

<style scoped>
.formulario {
  grid-template-columns: minmax(0, 1fr);
}
.fila {
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
}
.campo input,
.campo select {
  min-width: 0;
  width: 100%;
  box-sizing: border-box;
}
.botones {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}
.nota {
  color: var(--texto-suave);
  font-size: 0.85rem;
}
h3 {
  margin: 0;
  font-size: 1rem;
}
.check {
  display: flex;
  gap: 0.5rem;
  align-items: flex-start;
  font-size: 0.9rem;
}
.recien {
  display: grid;
  gap: 0.5rem;
  border-left: 4px solid var(--exito);
}
.recien input {
  font: inherit;
  font-size: 0.85rem;
  padding: 0.5rem;
  border: 1px solid var(--borde);
  border-radius: var(--radio-control);
  background: var(--bg);
  color: var(--texto);
  min-width: 0;
}
.recien small {
  color: var(--texto-suave);
}
.link {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  align-items: center;
  padding: 0.5rem 0;
  border-top: 1px solid var(--borde);
}
.link small {
  display: block;
  color: var(--texto-suave);
}
.inactivo {
  opacity: 0.6;
}
</style>
