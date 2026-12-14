<script setup lang="ts">
const props = defineProps<{ carnet: Carnet }>()

const m = computed(() => props.carnet.mascota)
const hoy = fechaLocal(new Date())
const vacunas = computed(() => props.carnet.preventivos.filter((p) => p.tipo === 'vacuna'))
const otros = computed(() => props.carnet.preventivos.filter((p) => p.tipo !== 'vacuna'))
const proximas = computed(() =>
  [...props.carnet.preventivos]
    .filter((p) => p.proxima_en)
    .filter((p, i, todos) => todos.findIndex((q) => q.tipo === p.tipo && q.producto === p.producto) === i)
    .sort((a, b) => a.proxima_en!.localeCompare(b.proxima_en!)),
)

function quien(p: PreventivoCarnet) {
  if (p.negocio) return p.negocio.nombre
  return p.cargada_por_tutor ? 'Cargada por la familia' : '—'
}
</script>

<template>
  <article class="carnet carnet-imprimible">
    <header class="encabezado">
      <span class="marca"><img src="/icono.svg" alt="" width="22" height="22" /> Vete</span>
      <span>Carnet sanitario</span>
    </header>

    <section class="identidad">
      <img v-if="m.foto" :src="m.foto" alt="" class="foto" />
      <span v-else class="foto sin" aria-hidden="true"><Icono :nombre="ICONO_ESPECIE[m.especie] ?? 'paw'" /></span>
      <div>
        <h2>{{ m.nombre }}</h2>
        <dl>
          <div><dt>Especie</dt><dd>{{ ESPECIES[m.especie] ?? m.especie }}</dd></div>
          <div v-if="m.raza"><dt>Raza</dt><dd>{{ m.raza }}</dd></div>
          <div v-if="m.sexo !== 'desconocido'"><dt>Sexo</dt><dd>{{ m.sexo === 'macho' ? 'Macho' : 'Hembra' }}</dd></div>
          <div v-if="m.fecha_nacimiento">
            <dt>Nacimiento</dt>
            <dd>{{ m.nacimiento_aproximado ? 'aprox. ' : '' }}{{ fechaCorta(m.fecha_nacimiento) }} ({{ edad(m.fecha_nacimiento) }})</dd>
          </div>
          <div v-if="m.castrada !== null"><dt>Castración</dt><dd>{{ m.castrada ? 'Sí' : 'No' }}</dd></div>
          <div v-if="m.microchip"><dt>Microchip</dt><dd>{{ m.microchip }}</dd></div>
          <div v-if="m.color"><dt>Color</dt><dd>{{ m.color }}</dd></div>
          <div v-if="m.senas"><dt>Señas</dt><dd>{{ m.senas }}</dd></div>
          <div v-if="carnet.peso"><dt>Último peso</dt><dd>{{ String(carnet.peso.kg).replace('.', ',') }} kg ({{ fechaCorta(carnet.peso.fecha) }})</dd></div>
        </dl>
      </div>
    </section>

    <section v-if="carnet.condiciones.length" class="bloque alertas">
      <h3>Alergias y condiciones</h3>
      <ul>
        <li v-for="c in carnet.condiciones" :key="c.descripcion">
          <strong>{{ c.tipo === 'alergia' ? 'Alergia' : c.tipo === 'cronica' ? 'Crónica' : 'Atención' }}:</strong> {{ c.descripcion }}
        </li>
      </ul>
    </section>

    <section v-if="proximas.length" class="bloque">
      <h3>Próximas dosis</h3>
      <ul class="proximas">
        <li v-for="p in proximas" :key="`${p.tipo}${p.producto}`" :class="{ vencida: p.proxima_en! < hoy }">
          {{ fechaCorta(p.proxima_en!) }} · {{ TIPOS_PREVENTIVO[p.tipo] ?? p.tipo }}: {{ p.producto }}
          <small v-if="p.proxima_en! < hoy">(atrasada)</small>
        </li>
      </ul>
    </section>

    <section class="bloque">
      <h3>Vacunas</h3>
      <p v-if="!vacunas.length" class="vacio">No hay vacunas registradas.</p>
      <table v-else>
        <thead>
          <tr><th>Fecha</th><th>Vacuna</th><th>Próxima</th><th>Aplicó</th></tr>
        </thead>
        <tbody>
          <tr v-for="(p, i) in vacunas" :key="i">
            <td>{{ fechaCorta(p.aplicada_en) }}</td>
            <td>{{ p.producto }}<small v-if="p.lote"> · lote {{ p.lote }}</small></td>
            <td>{{ p.proxima_en ? fechaCorta(p.proxima_en) : '—' }}</td>
            <td>{{ quien(p) }}</td>
          </tr>
        </tbody>
      </table>
    </section>

    <section class="bloque">
      <h3>Desparasitaciones y otros</h3>
      <p v-if="!otros.length" class="vacio">No hay registros.</p>
      <table v-else>
        <thead>
          <tr><th>Fecha</th><th>Tipo</th><th>Producto</th><th>Próxima</th><th>Aplicó</th></tr>
        </thead>
        <tbody>
          <tr v-for="(p, i) in otros" :key="i">
            <td>{{ fechaCorta(p.aplicada_en) }}</td>
            <td>{{ (TIPOS_PREVENTIVO[p.tipo] ?? p.tipo).replace('Desparasitación ', '') }}</td>
            <td>{{ p.producto }}</td>
            <td>{{ p.proxima_en ? fechaCorta(p.proxima_en) : '—' }}</td>
            <td>{{ quien(p) }}</td>
          </tr>
        </tbody>
      </table>
    </section>

    <section v-if="carnet.contacto" class="bloque">
      <h3>Contacto de la familia</h3>
      <p>{{ carnet.contacto.nombre }}<template v-if="carnet.contacto.telefono"> · {{ carnet.contacto.telefono }}</template></p>
    </section>

    <footer>
      Generado en Vete el {{ fechaCorta(carnet.generado_en) }}. Los registros con el nombre de una veterinaria los cargó esa veterinaria; los que dicen "Cargada por la familia" no están verificados.
      No reemplaza la libreta sanitaria firmada cuando la piden.
    </footer>
  </article>
</template>

<style scoped>
.carnet {
  background: var(--superficie);
  border: 1px solid var(--borde);
  border-radius: var(--radio);
  overflow: hidden;
  color: var(--texto);
}
.encabezado {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0.6rem 1rem;
  background: var(--accion);
  color: var(--accion-texto);
  font-weight: 600;
  print-color-adjust: exact;
  -webkit-print-color-adjust: exact;
}
.marca {
  display: flex;
  gap: 0.4rem;
  align-items: center;
}
.identidad {
  display: flex;
  gap: 1rem;
  padding: 1rem;
  align-items: flex-start;
}
.foto {
  width: 96px;
  height: 96px;
  flex-shrink: 0;
  border-radius: 12px;
  object-fit: cover;
}
.sin {
  display: grid;
  place-items: center;
  font-size: 3rem;
  background: var(--acento-suave);
}
h2 {
  margin: 0 0 0.4rem;
  font-size: 1.4rem;
}
dl {
  display: grid;
  gap: 0.15rem;
  margin: 0;
  font-size: 0.9rem;
}
dl div {
  display: flex;
  gap: 0.4rem;
}
dt {
  color: var(--texto-suave);
  min-width: 6.5rem;
}
dd {
  margin: 0;
}
.bloque {
  padding: 0.75rem 1rem;
  border-top: 1px solid var(--borde);
}
h3 {
  margin: 0 0 0.5rem;
  font-size: 1rem;
  color: var(--accion);
}
.alertas {
  background: color-mix(in srgb, var(--peligro) 8%, transparent);
}
ul {
  margin: 0;
  padding-left: 1.1rem;
  font-size: 0.9rem;
}
.vencida {
  color: var(--peligro);
}
table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.85rem;
}
th,
td {
  text-align: left;
  padding: 0.35rem 0.4rem 0.35rem 0;
  border-bottom: 1px solid var(--borde);
  vertical-align: top;
}
th {
  color: var(--texto-suave);
  font-weight: 600;
}
td small {
  color: var(--texto-suave);
}
.vacio {
  margin: 0;
  font-size: 0.9rem;
  color: var(--texto-suave);
}
footer {
  padding: 0.75rem 1rem;
  border-top: 1px solid var(--borde);
  font-size: 0.75rem;
  color: var(--texto-suave);
}
@media (max-width: 420px) {
  .identidad {
    flex-direction: column;
    align-items: center;
    text-align: center;
  }
  dl div {
    justify-content: center;
  }
  dt {
    min-width: 0;
  }
}
@media print {
  .carnet {
    color: #000;
    background: #fff;
  }
}
</style>
