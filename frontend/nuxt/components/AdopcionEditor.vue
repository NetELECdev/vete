<script setup lang="ts">
defineProps<{
  b: {
    nombre: string
    especie: string
    sexo: string
    tamano: string
    fecha_nacimiento: string
    castrada: boolean
    vacunada: boolean
    desparasitada: boolean
    descripcion: string
    requisitos: string
    estado: string
  }
  conEstado?: boolean
}>()
const hoy = fechaLocal(new Date())
</script>

<template>
  <div class="formulario">
    <div class="fila">
      <label class="campo">
        Nombre
        <input v-model="b.nombre" maxlength="60" required />
      </label>
      <label class="campo">
        Especie
        <select v-model="b.especie">
          <option v-for="(t, k) in ESPECIES" :key="k" :value="k">{{ t }}</option>
        </select>
      </label>
    </div>
    <div class="fila">
      <label class="campo">
        Sexo
        <select v-model="b.sexo">
          <option v-for="(t, k) in SEXOS" :key="k" :value="k">{{ t }}</option>
        </select>
      </label>
      <label class="campo">
        Tamaño
        <select v-model="b.tamano">
          <option value="">Sin dato</option>
          <option v-for="(t, k) in TAMANO_UNO" :key="k" :value="k">{{ t }}</option>
        </select>
      </label>
      <label class="campo">
        Nacimiento (aproximado)
        <input v-model="b.fecha_nacimiento" type="date" :max="hoy" />
      </label>
    </div>
    <div class="checks">
      <label><input v-model="b.castrada" type="checkbox" /> Castrado/a</label>
      <label><input v-model="b.vacunada" type="checkbox" /> Vacunado/a</label>
      <label><input v-model="b.desparasitada" type="checkbox" /> Desparasitado/a</label>
    </div>
    <label class="campo">
      Cómo es
      <textarea v-model="b.descripcion" rows="3" maxlength="2000" placeholder="Carácter, cómo se lleva con otros animales y con chicos, salud…" />
    </label>
    <label class="campo">
      Requisitos para adoptar (opcional)
      <textarea v-model="b.requisitos" rows="2" maxlength="1000" placeholder="Ej.: patio cerrado, visita previa, compromiso de castración" />
    </label>
    <label v-if="conEstado" class="campo">
      Estado
      <select v-model="b.estado">
        <option value="disponible">En adopción (recibe solicitudes)</option>
        <option value="reservada">Reservada (se ve, pero no recibe solicitudes)</option>
        <option value="pausada">Pausada (no se ve)</option>
      </select>
    </label>
  </div>
</template>

<style scoped>
.checks {
  display: flex;
  flex-wrap: wrap;
  gap: 1rem;
}
.checks label {
  display: flex;
  gap: 0.4rem;
  align-items: center;
}
</style>
