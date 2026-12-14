<script setup lang="ts">
useHead({
  title: 'Primeros auxilios para mascotas · Vete',
  meta: [{ name: 'description', content: 'Qué hacer ante una urgencia con tu perro o gato mientras llegás a la veterinaria.' }],
})

interface Guia {
  id: string
  titulo: string
  hacer: string[]
  evitar?: string[]
}

const urgencias = [
  'Le cuesta respirar, respira con la boca abierta (en gatos) o tiene las encías pálidas, grises o azuladas.',
  'Panza hinchada y dura, con arcadas sin poder vomitar (sobre todo en perros grandes).',
  'Gato macho que entra al arenero y no puede orinar.',
  'Convulsiones, desmayo o no se puede parar.',
  'Sangrado que no para después de 5 minutos de presión.',
  'Atropello, caída de altura o pelea, aunque parezca estar bien.',
  'Comió algo tóxico, aunque todavía no tenga síntomas.',
  'Vómitos o diarrea con sangre, o muchos episodios seguidos.',
]

const guias: Guia[] = [
  {
    id: 'calor',
    titulo: 'Golpe de calor',
    hacer: [
      'Llevalo a la sombra o a un lugar fresco y ventilado.',
      'Mojalo con agua fresca (no helada), sobre todo cuello, axilas, ingle y patas. Usá un ventilador si tenés.',
      'Ofrecele agua de a poco, sin forzarlo a tomar.',
      'Andá a la veterinaria aunque parezca recuperarse: el daño interno puede aparecer horas después.',
    ],
    evitar: ['No uses hielo ni agua helada: cierra los vasos de la piel y empeora el cuadro.', 'No lo tapes con toallas mojadas que queden quietas encima: retienen el calor.'],
  },
  {
    id: 'toxicos',
    titulo: 'Intoxicación',
    hacer: [
      'Sacale de alcance lo que comió y guardá el envase o una foto de la etiqueta.',
      'Anotá qué comió, cuánto y a qué hora.',
      'Llamá o andá ya a la veterinaria, aunque todavía no tenga síntomas.',
      'Tóxicos frecuentes: chocolate, uvas y pasas, xilitol (chicles y golosinas sin azúcar), cebolla y ajo, paracetamol e ibuprofeno, raticidas, anticongelante, plantas como el lilium (muy grave en gatos).',
    ],
    evitar: ['No le provoques el vómito por tu cuenta ni le des leche, aceite o sal: algunos tóxicos hacen más daño al volver.'],
  },
  {
    id: 'sangrado',
    titulo: 'Heridas y sangrado',
    hacer: [
      'Hacé presión firme sobre la herida con una gasa o un paño limpio durante 5 a 10 minutos sin mirar.',
      'Si el paño se empapa, poné otro encima sin sacar el primero.',
      'Si la herida es chica y ya no sangra, lavala con agua limpia o solución fisiológica y cubrila.',
      'Las mordeduras siempre tienen que verse en la veterinaria, aunque parezcan chicas.',
    ],
    evitar: ['No hagas torniquetes.', 'No pongas alcohol, agua oxigenada ni pomadas sin indicación.'],
  },
  {
    id: 'ahogo',
    titulo: 'Atragantamiento',
    hacer: [
      'Si respira y tose, no le metas la mano: dejalo toser y andá a la veterinaria.',
      'Si no puede respirar y ves el objeto, abrile la boca con cuidado y sacalo con los dedos o una pinza, sin empujarlo más adentro.',
      'Si no sale: perro o gato chico, sostenelo con la cabeza hacia abajo; perro grande, abrazalo desde atrás y hacé compresiones firmes hacia adentro y arriba justo debajo de las costillas.',
      'Aunque lo saques, hacelo revisar.',
    ],
    evitar: ['Cuidado con las mordidas: un animal que se ahoga muerde sin querer.'],
  },
  {
    id: 'convulsion',
    titulo: 'Convulsiones',
    hacer: [
      'Alejá muebles y objetos con los que se pueda golpear, y apagá luces y ruidos.',
      'Mirá la hora: si dura más de 5 minutos o tiene una atrás de otra, es una urgencia.',
      'Cuando termine, dejalo tranquilo en un lugar seguro y llevalo a la veterinaria.',
      'Si podés, filmalo: le sirve mucho al veterinario.',
    ],
    evitar: ['No le metas la mano en la boca ni le tires de la lengua: no se la va a tragar.', 'No le des agua ni comida hasta que esté bien despierto.'],
  },
  {
    id: 'trauma',
    titulo: 'Atropello, caídas y fracturas',
    hacer: [
      'Acercate despacio: con dolor puede morder. Si hace falta, hacé un bozal con una venda o un cordón (nunca si vomita o le cuesta respirar).',
      'Movelo lo menos posible: usá una tabla, una caja o una manta tensa como camilla, con la espalda derecha.',
      'Cubrilo para que no pierda calor y andá ya a la veterinaria.',
    ],
    evitar: ['No intentes acomodar un hueso ni entablillar por tu cuenta.'],
  },
  {
    id: 'picaduras',
    titulo: 'Picaduras, sapos y alacranes',
    hacer: [
      'Si se le hincha la cara o el cuello, o le cuesta respirar, andá ya a la veterinaria.',
      'Si mordió un sapo: enjuagale la boca con agua corriendo de costado, con la cabeza hacia abajo para que no trague, y consultá.',
      'Ante picadura de alacrán o araña, mantenelo quieto y llevalo a la veterinaria lo antes posible.',
    ],
    evitar: ['No le des antialérgicos de personas sin indicación: la dosis es distinta.'],
  },
]
</script>

<template>
  <main class="pagina">
    <h1>Primeros auxilios</h1>
    <p class="aviso">
      Estas guías te ayudan mientras llegás a la veterinaria. <strong>No reemplazan la consulta.</strong> Ante la duda, llamá a tu
      veterinaria o buscá una de guardia.
    </p>
    <NuxtLink class="boton" to="/explorar">Buscar veterinarias cerca</NuxtLink>

    <section class="tarjeta urgente">
      <h2>Andá ya a la veterinaria si…</h2>
      <ul>
        <li v-for="u in urgencias" :key="u">{{ u }}</li>
      </ul>
    </section>

    <nav class="indice" aria-label="Guías">
      <a v-for="g in guias" :key="g.id" :href="`#${g.id}`">{{ g.titulo }}</a>
    </nav>

    <details v-for="g in guias" :id="g.id" :key="g.id" class="tarjeta guia">
      <summary>{{ g.titulo }}</summary>
      <h3>Qué hacer</h3>
      <ol>
        <li v-for="h in g.hacer" :key="h">{{ h }}</li>
      </ol>
      <template v-if="g.evitar?.length">
        <h3>Qué no hacer</h3>
        <ul class="evitar">
          <li v-for="e in g.evitar" :key="e">{{ e }}</li>
        </ul>
      </template>
    </details>

    <p class="nota">Tené a mano el teléfono de tu veterinaria y de una guardia 24 h. Información general, revisada por última vez en diciembre de 2026.</p>
  </main>
</template>

<style scoped>
.aviso {
  margin: 0 0 0.75rem;
  padding: 0.75rem;
  border-radius: var(--radio-control);
  background: var(--chip-pendiente-bg);
  color: var(--chip-pendiente-texto);
}
.urgente {
  margin: 1rem 0;
  border-left: 4px solid var(--peligro);
}
.urgente h2 {
  margin: 0 0 0.5rem;
  font-size: 1.05rem;
  color: var(--peligro);
}
.urgente ul,
.guia ol,
.guia ul {
  margin: 0;
  padding-left: 1.2rem;
  display: grid;
  gap: 0.35rem;
}
.indice {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
  margin: 0 0 0.75rem;
}
.indice a {
  font-size: 0.85rem;
  padding: 0.25rem 0.6rem;
  border-radius: 999px;
  background: var(--chip-ok-bg);
  color: var(--chip-ok-texto);
  text-decoration: none;
}
.guia {
  margin-bottom: 0.5rem;
}
.guia summary {
  cursor: pointer;
  font-weight: 700;
  font-size: 1.05rem;
  color: var(--accion);
}
.guia h3 {
  font-size: 0.95rem;
  margin: 0.75rem 0 0.35rem;
}
.evitar li::marker {
  content: '✕  ';
  color: var(--peligro);
}
.nota {
  color: var(--texto-suave);
  font-size: 0.85rem;
  margin-top: 1rem;
}
</style>
