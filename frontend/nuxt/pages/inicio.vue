<script setup lang="ts">
definePageMeta({ middleware: 'auth' })
useHead({ title: 'Mi cuenta · Vete' })

const sesion = useSesion()
const api = useApi()
const yo = sesion.yo

onMounted(() => {
  api.cargarYo().catch(() => {})
})

function salir() {
  sesion.cerrar()
  navigateTo('/', { replace: true })
}

const textoEstado: Record<string, string> = {
  pendiente: 'En revisión',
  aprobado: 'Publicado',
  rechazado: 'Rechazado',
  suspendido: 'Suspendido',
}

const textoRol: Record<string, string> = {
  titular: 'Titular',
  profesional: 'Profesional',
  recepcion: 'Recepción',
}
</script>

<template>
  <main class="pagina">
    <header class="encabezado">
      <h1>Hola{{ yo?.usuario.nombre ? `, ${yo.usuario.nombre}` : '' }}</h1>
      <button class="enlace" type="button" @click="salir">Salir</button>
    </header>

    <section v-if="yo" class="formulario">
      <h2>Mis mascotas</h2>
      <NuxtLink to="/asistente" class="boton secundario"><Icono nombre="message-circle" /> Preguntale al asistente de cuidados</NuxtLink>
      <MisMascotas />

      <h2 id="pedidos">Mis pedidos</h2>
      <MisPedidos />

      <h2 id="estadias">Alojamiento y guardería</h2>
      <MisEstadias />

      <h2 id="perdidas">Mis avisos de perdidas y encontradas</h2>
      <MisPerdidas />

      <h2 id="lugares">Lugares pet friendly que sumé</h2>
      <MisLugares />

      <h2 id="adopciones">Adopciones</h2>
      <MisAdopciones />

      <h2 id="programas">Mis programas</h2>
      <MisProgramas />

      <h2 id="aportes">Mis aportes a campañas</h2>
      <MisAportes />

      <h2 id="antecedentes">Mis antecedentes</h2>
      <MisAntecedentes />

      <h2>Mis puntos</h2>
      <MisPuntos />

      <h2>Calendario del celular</h2>
      <CalendarioCelular />

      <h2 id="apariencia">Apariencia</h2>
      <div class="tarjeta"><SelectorTema /></div>

      <h2>Mis datos</h2>
      <MisDatos />

      <template v-if="yo.prestadores.length">
        <h2>Mis negocios</h2>
        <NuxtLink v-for="p in yo.prestadores" :key="p.id" :to="`/negocio/${p.id}`" class="tarjeta negocio">
          <div>
            <strong>{{ p.nombre }}</strong>
            <small>{{ TIPOS_PRESTADOR[p.tipo] ?? p.tipo }} · {{ textoRol[p.rol] ?? p.rol }}</small>
          </div>
          <span class="etiqueta" :data-estado="p.estado">{{ textoEstado[p.estado] ?? p.estado }}</span>
        </NuxtLink>
      </template>

      <p class="mensaje sumar">
        ¿Tenés una veterinaria, un pet shop, un refugio u ofrecés servicios para mascotas?
        <NuxtLink to="/negocio/nuevo">Sumá tu negocio</NuxtLink>
      </p>

      <NuxtLink v-if="yo.usuario.rol === 'admin'" class="boton secundario" to="/admin/prestadores">
        Revisar altas de negocios
      </NuxtLink>
      <NuxtLink v-if="yo.usuario.rol === 'admin'" class="boton secundario" to="/admin/resenas">Revisar reseñas reportadas</NuxtLink>
      <NuxtLink v-if="yo.usuario.rol === 'admin'" class="boton secundario" to="/admin/contenidos">Contenidos de Aprender</NuxtLink>
      <NuxtLink v-if="yo.usuario.rol === 'admin'" class="boton secundario" to="/admin/lugares">Lugares pet friendly</NuxtLink>
    </section>
    <p v-else class="mensaje">Cargando…</p>
  </main>
</template>

<style scoped>
.encabezado {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
}
h2 {
  font-size: 1rem;
  margin: 0.75rem 0 0;
  color: var(--texto-suave);
}
.negocio {
  color: inherit;
  text-decoration: none;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
}
.negocio small {
  display: block;
  color: var(--texto-suave);
}
.sumar {
  margin-top: 1rem;
  color: var(--texto-suave);
}
.sumar a {
  color: var(--accion);
  font-weight: 600;
}
</style>
