<script setup lang="ts">
useHead({
  title: 'Política de privacidad · Vete',
  meta: [{ name: 'description', content: 'Qué datos guarda Vete, para qué los usa, con quién los comparte y cómo borrarlos.' }],
})

const conf = useRuntimeConfig().public
const responsable = conf.privacidadResponsable || 'el equipo de Vete'
const email = conf.privacidadEmail
const ACTUALIZADA = '22 de diciembre de 2026'
</script>

<template>
  <main class="pagina legal">
    <h1>Política de privacidad</h1>
    <p class="nota">Última actualización: {{ ACTUALIZADA }}</p>

    <p>
      Vete es una app para coordinar el cuidado de mascotas entre sus tutores, veterinarias, cuidadores, comercios y refugios.
      Acá contamos qué datos guardamos, para qué, con quién los compartimos y cómo podés pedir verlos, corregirlos o borrarlos.
    </p>

    <h2>Quién es responsable</h2>
    <p>
      El responsable de los datos es {{ responsable }}.
      <template v-if="email">Para cualquier consulta sobre tus datos escribinos a <a :href="`mailto:${email}`">{{ email }}</a>.</template>
    </p>

    <h2>Qué datos guardamos</h2>
    <ul>
      <li><strong>Tu cuenta:</strong> email, nombre y, si lo cargás, tu celular y si aceptás avisos por WhatsApp. Si ingresás con Google, recibimos solo tu email y tu nombre; nunca vemos tu contraseña de Google.</li>
      <li><strong>Tus mascotas:</strong> nombre, especie, raza, fecha de nacimiento, microchip, fotos, peso, vacunas, desparasitaciones, alergias, cuidados diarios, gastos y las personas con las que la compartís.</li>
      <li><strong>Salud:</strong> la historia clínica, recetas y archivos que cargan las veterinarias y especialistas que atienden a tu mascota. Los ven los tutores de la mascota y el negocio que la atendió.</li>
      <li><strong>Turnos, reservas y compras:</strong> turnos, estadías, paseos, pedidos, cupones y puntos, y los mensajes y fotos que intercambiás con un cuidador o una guardería.</li>
      <li><strong>Ubicación, solo cuando la usás:</strong> la zona de un aviso de mascota perdida (redondeada a unos 100 metros), la ubicación de un lugar que proponés, el recorrido de un paseo mientras el paseador lo registra, y la ubicación que comparte quien encuentra a tu mascota con la chapita QR si decide compartirla. "Cerca mío" usa tu ubicación para buscar y no la guarda.</li>
      <li><strong>Comunidad:</strong> reseñas, opiniones sobre lugares, avisos de perdidas y encontradas, solicitudes de adopción, aportes a campañas, velas en el memorial y tu progreso en los programas de Aprender.</li>
      <li><strong>Calificaciones como tutor:</strong> los negocios que te atendieron pueden calificarte. Un refugio ve ese resumen solo si, al pedir una adopción, aceptás compartirlo.</li>
      <li><strong>Asistente de cuidados:</strong> tus preguntas se envían a Anthropic para generar la respuesta. Vete no guarda la conversación (queda solo en tu navegador hasta que cerrás la pestaña); solo guarda cuántos mensajes usaste por día.</li>
      <li><strong>En tu navegador:</strong> guardamos tu sesión, el modo claro u oscuro, el último perfil que usaste y si ya viste la bienvenida. No usamos cookies de publicidad ni herramientas de seguimiento.</li>
    </ul>

    <h2>Para qué los usamos</h2>
    <ul>
      <li>Para que la app funcione: mostrar tus mascotas, pedir turnos, reservar, comprar, chatear y publicar.</li>
      <li>Para mandarte avisos y recordatorios de turnos, reservas, vacunas y mensajes, por email y, si lo aceptás, por WhatsApp.</li>
      <li>Para cuidar la seguridad: limitar intentos abusivos y moderar contenido reportado.</li>
    </ul>
    <p>No vendemos ni alquilamos tus datos, ni los usamos para publicidad.</p>

    <h2>Qué se ve en público</h2>
    <p>
      Sin iniciar sesión se pueden ver las fichas de los negocios aprobados, los avisos de perdidas y encontradas (con la zona aproximada y el teléfono solo si elegiste mostrarlo),
      lo que elegiste mostrar en la chapita QR, el carnet de una mascota solo a quien le mandaste el link, los memoriales que marcaste como públicos, las reseñas y las opiniones sobre lugares.
    </p>

    <h2>Con quién los compartimos</h2>
    <p>Con los negocios que elegís usar, solo lo necesario para atenderte. Y con estos proveedores, que procesan los datos por cuenta de Vete:</p>
    <ul>
      <li><strong>Supabase:</strong> base de datos, archivos e inicio de sesión.</li>
      <li><strong>Render:</strong> servidor de la app.</li>
      <li><strong>Netlify:</strong> publicación del sitio.</li>
      <li><strong>Resend:</strong> envío de emails.</li>
      <li><strong>Twilio:</strong> envío de mensajes de WhatsApp, cuando esté activado.</li>
      <li><strong>Anthropic:</strong> respuestas del asistente de cuidados.</li>
      <li><strong>Google:</strong> inicio de sesión con Google, si lo elegís.</li>
      <li><strong>OpenStreetMap:</strong> los mapas. Al cargarlos, sus servidores reciben tu dirección IP.</li>
    </ul>
    <p>Algunos de estos proveedores guardan los datos fuera de la Argentina. También podemos compartir datos si lo exige una autoridad con una orden legal.</p>

    <h2>Datos de Google</h2>
    <p>
      Cuando ingresás con Google, Vete usa tu email y tu nombre solo para crear tu cuenta e identificarte. No accede a tus contactos, archivos ni otros datos de tu cuenta de Google,
      y cumple la Política de Datos del Usuario de los Servicios de API de Google, incluidos sus requisitos de uso limitado.
    </p>

    <h2>Cuánto tiempo los guardamos</h2>
    <p>
      Mientras tengas tu cuenta. Los avisos de perdidas dejan de mostrarse a los 120 días y los links del carnet vencen en el plazo que elegiste.
      Si borrás tu cuenta, borramos tus datos, salvo lo que la ley obligue a conservar. La historia clínica que cargó una veterinaria es un registro de ese profesional y queda en su sistema; lo que cargó tu familia (cuidados, gastos, chapita, carnets compartidos y fotos) se borra. Si la mascota tiene otros tutores en Vete, queda con ellos.
    </p>

    <h2>Tus derechos</h2>
    <p>
      Podés ver y corregir tus datos en Mi cuenta, y borrar tu cuenta vos mismo desde Mi cuenta → Borrar mi cuenta.
      También podés pedirnos ver, corregir o borrar tus datos<template v-if="email"> escribiendo a <a :href="`mailto:${email}`">{{ email }}</a></template>.
      Tus datos de cuenta los podés corregir vos mismo en Mi cuenta.
    </p>
    <p>
      El titular de los datos personales tiene la facultad de ejercer el derecho de acceso a los mismos en forma gratuita a intervalos no inferiores a seis meses, salvo que se acredite un interés legítimo al efecto conforme lo establecido en el artículo 14, inciso 3 de la Ley N° 25.326.
      La Agencia de Acceso a la Información Pública, en su carácter de Órgano de Control de la Ley N° 25.326, tiene la atribución de atender las denuncias y reclamos que interpongan quienes resulten afectados en sus derechos por incumplimiento de las normas vigentes en materia de protección de datos personales.
    </p>

    <h2>Menores</h2>
    <p>Vete no pide una edad mínima para usarla. Si quien la usa es menor de edad, recomendamos que lo haga con el acompañamiento de una persona adulta responsable.</p>

    <h2>Cambios</h2>
    <p>Si cambiamos esta política, actualizamos la fecha de arriba y, si el cambio es importante, te avisamos por email.</p>

    <p class="volver"><NuxtLink to="/">Volver al inicio</NuxtLink></p>
  </main>
</template>

<style scoped>
.legal {
  line-height: 1.6;
}
.legal h2 {
  margin: 1.5rem 0 0.4rem;
  font-size: 1.1rem;
  color: var(--marca);
}
.legal p,
.legal ul {
  margin: 0.4rem 0;
}
.legal li {
  margin: 0.35rem 0;
}
.nota {
  color: var(--texto-suave);
  font-size: 0.9rem;
}
.volver {
  margin-top: 2rem;
}
</style>
