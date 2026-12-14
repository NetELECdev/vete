<script setup lang="ts">
useHead({
  title: 'Memorial · Vete',
  meta: [{ name: 'description', content: 'Un lugar para recordar a las mascotas que ya no están.' }],
})

interface Recuerdo {
  id: string
  nombre: string
  especie: string
  raza: string | null
  foto: string | null
  nacio: string | null
  fallecida_en: string
  mensaje: string | null
  velas: number
}

const api = useApi()
const items = ref<Recuerdo[] | null>(null)
const pagina = ref(1)
const hayMas = ref(false)
const encendidas = ref<Set<string>>(new Set())
const error = ref('')

async function cargar(mas = false) {
  try {
    const r = await api.get<{ items: Recuerdo[]; hay_mas: boolean }>(`/publico/memoriales?pagina=${pagina.value}`)
    items.value = mas ? [...(items.value ?? []), ...r.items] : r.items
    hayMas.value = r.hay_mas
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo cargar'
    items.value = items.value ?? []
  }
}

async function vela(r: Recuerdo) {
  if (encendidas.value.has(r.id)) return
  try {
    const res = await api.post<{ velas: number }>(`/publico/memoriales/${r.id}/vela`)
    r.velas = res.velas
    encendidas.value = new Set([...encendidas.value, r.id])
    sessionStorage.setItem('vete_velas', JSON.stringify([...encendidas.value]))
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'No se pudo encender'
  }
}

onMounted(() => {
  try {
    encendidas.value = new Set(JSON.parse(sessionStorage.getItem('vete_velas') ?? '[]'))
  } catch {
    /* sin datos */
  }
  cargar()
})
</script>

<template>
  <main class="pagina">
    <h1>Memorial</h1>
    <p class="mensaje suave">Un lugar para recordar a las mascotas que ya no están. Podés encenderles una vela.</p>
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <p v-if="!items" class="mensaje">Cargando…</p>
    <p v-else-if="!items.length" class="mensaje">Todavía no hay recuerdos compartidos.</p>

    <div class="grilla">
      <article v-for="r in items ?? []" :key="r.id" class="tarjeta recuerdo">
        <img v-if="r.foto" :src="r.foto" alt="" loading="lazy" />
        <span v-else class="sin" aria-hidden="true"><Icono :nombre="ICONO_ESPECIE[r.especie] ?? 'paw'" /></span>
        <strong>{{ r.nombre }}</strong>
        <small>{{ r.nacio ? `${r.nacio} – ` : '' }}{{ r.fallecida_en.slice(0, 4) }}{{ r.raza ? ` · ${r.raza}` : '' }}</small>
        <p v-if="r.mensaje">{{ r.mensaje }}</p>
        <button class="boton secundario vela" type="button" :disabled="encendidas.has(r.id)" @click="vela(r)">
          <Icono nombre="candle" /> {{ r.velas }}{{ encendidas.has(r.id) ? ' · encendiste una' : '' }}
        </button>
      </article>
    </div>
    <button v-if="hayMas" class="boton secundario mas" type="button" @click="pagina++; cargar(true)">Ver más</button>
    <p class="mensaje suave nota">Para sumar a tu mascota, entrá a su ficha → pestaña Memorial.</p>
  </main>
</template>

<style scoped>
.suave {
  color: var(--texto-suave);
}
.grilla {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
  gap: 0.75rem;
  margin-top: 1rem;
}
.recuerdo {
  display: grid;
  justify-items: center;
  align-content: start;
  gap: 0.3rem;
  text-align: center;
}
.recuerdo img,
.sin {
  width: 96px;
  height: 96px;
  border-radius: 50%;
  object-fit: cover;
  filter: grayscale(0.3);
}
.sin {
  display: grid;
  place-items: center;
  font-size: 2.5rem;
  background: var(--acento-suave);
}
.recuerdo small {
  color: var(--texto-suave);
}
.recuerdo p {
  margin: 0.2rem 0;
  font-size: 0.85rem;
  font-style: italic;
  white-space: pre-line;
}
.vela {
  padding: 0.35rem 0.7rem;
  font-size: 0.85rem;
}
.mas {
  display: block;
  margin: 1rem auto 0;
}
.nota {
  margin-top: 1.25rem;
}
</style>
