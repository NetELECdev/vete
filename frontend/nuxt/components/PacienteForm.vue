<script setup lang="ts">
const props = defineProps<{ inicial?: Paciente | null; guardando: boolean; error: string }>()
const emit = defineEmits<{ guardar: [cuerpo: Record<string, unknown>]; cancelar: [] }>()

const m = props.inicial?.mascota
const t = props.inicial?.tutor
const d = reactive({
  nombre: m?.nombre ?? '',
  especie: m?.especie ?? 'perro',
  raza: m?.raza ?? '',
  sexo: m?.sexo ?? 'desconocido',
  fecha_nacimiento: m?.fecha_nacimiento ?? '',
  nacimiento_aproximado: m?.nacimiento_aproximado ?? false,
  castrada: m?.castrada === null || m?.castrada === undefined ? '' : String(m.castrada),
  microchip: m?.microchip ?? '',
  color: m?.color ?? '',
  senas: m?.senas ?? '',
  numero_historia: props.inicial?.numero_historia ?? '',
  notas: props.inicial?.notas ?? '',
  tutor_nombre: t?.nombre ?? '',
  tutor_email: t?.email ?? '',
  tutor_telefono: t?.telefono ?? '',
  tutor_whatsapp: t?.whatsapp_acepta ?? false,
})
const tutorConCuenta = !!t?.tiene_cuenta

function enviar() {
  const vacio = (v: string) => (v.trim() === '' ? null : v.trim())
  emit('guardar', {
    mascota: {
      nombre: d.nombre.trim(),
      especie: d.especie,
      raza: vacio(d.raza),
      sexo: d.sexo,
      fecha_nacimiento: vacio(d.fecha_nacimiento),
      nacimiento_aproximado: d.nacimiento_aproximado,
      castrada: d.castrada === '' ? null : d.castrada === 'true',
      microchip: vacio(d.microchip.replace(/\D/g, '')),
      color: vacio(d.color),
      senas: vacio(d.senas),
    },
    tutor: {
      nombre: d.tutor_nombre.trim(),
      email: vacio(d.tutor_email),
      telefono: normalizarCelular(d.tutor_telefono),
      whatsapp_acepta: d.tutor_whatsapp,
    },
    numero_historia: vacio(d.numero_historia),
    notas: vacio(d.notas),
  })
}
</script>

<template>
  <form class="tarjeta formulario" @submit.prevent="enviar">
    <h3>Mascota</h3>
    <div class="fila">
      <label class="campo">
        Nombre
        <input v-model="d.nombre" required maxlength="60" />
      </label>
      <label class="campo">
        Especie
        <select v-model="d.especie">
          <option v-for="(e, clave) in ESPECIES" :key="clave" :value="clave">{{ e }}</option>
        </select>
      </label>
    </div>
    <div class="fila">
      <label class="campo">
        Raza
        <input v-model="d.raza" maxlength="60" />
      </label>
      <label class="campo">
        Sexo
        <select v-model="d.sexo">
          <option value="macho">Macho</option>
          <option value="hembra">Hembra</option>
          <option value="desconocido">No sé</option>
        </select>
      </label>
    </div>
    <div class="fila">
      <label class="campo">
        Nacimiento
        <input v-model="d.fecha_nacimiento" type="date" />
      </label>
      <label class="campo">
        Castrado/a
        <select v-model="d.castrada">
          <option value="">No sé</option>
          <option value="true">Sí</option>
          <option value="false">No</option>
        </select>
      </label>
    </div>
    <label class="chico">
      <input v-model="d.nacimiento_aproximado" type="checkbox" />
      La fecha de nacimiento es aproximada
    </label>
    <div class="fila">
      <label class="campo">
        Microchip
        <input v-model="d.microchip" inputmode="numeric" maxlength="15" />
      </label>
      <label class="campo">
        N.º de historia
        <input v-model="d.numero_historia" maxlength="30" />
      </label>
    </div>
    <div class="fila">
      <label class="campo">
        Color
        <input v-model="d.color" maxlength="60" />
      </label>
      <label class="campo">
        Señas
        <input v-model="d.senas" maxlength="300" />
      </label>
    </div>

    <h3>Tutor</h3>
    <p v-if="tutorConCuenta" class="mensaje">El tutor tiene cuenta en Vete: sus datos los maneja él.</p>
    <template v-else>
      <label class="campo">
        Nombre y apellido
        <input v-model="d.tutor_nombre" required minlength="2" maxlength="80" />
      </label>
      <div class="fila">
        <label class="campo">
          Celular
          <input v-model="d.tutor_telefono" type="tel" placeholder="2625 123456 (sin 0 ni 15)" />
        </label>
        <label class="campo">
          Email
          <input v-model="d.tutor_email" type="email" />
        </label>
      </div>
      <label class="chico">
        <input v-model="d.tutor_whatsapp" type="checkbox" />
        El tutor aceptó recibir avisos por WhatsApp
      </label>
    </template>

    <label class="campo">
      Notas internas (opcional)
      <textarea v-model="d.notas" rows="2" maxlength="1000" />
    </label>
    <p v-if="error" class="mensaje error">{{ error }}</p>
    <div class="acciones">
      <button class="boton" :disabled="guardando">{{ guardando ? 'Guardando…' : 'Guardar paciente' }}</button>
      <button class="boton secundario" type="button" @click="emit('cancelar')">Cancelar</button>
    </div>
  </form>
</template>

<style scoped>
h3 {
  margin: 0.25rem 0 0;
  font-size: 0.95rem;
  color: var(--accion);
}
.chico {
  display: flex;
  gap: 0.5rem;
  align-items: center;
  font-size: 0.9rem;
}
.acciones {
  display: flex;
  gap: 0.5rem;
}
</style>
