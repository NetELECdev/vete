import { defineStore } from 'pinia'

export const useClinicaStore = defineStore('clinica', {
  state: () => ({
    clinicaActualId: null as string | null,
  }),
  actions: {
    elegir(id: string | null) {
      this.clinicaActualId = id
      if (import.meta.client) {
        if (id) localStorage.setItem('vete_clinica_actual', id)
        else localStorage.removeItem('vete_clinica_actual')
      }
    },
    restaurar() {
      if (import.meta.client) this.clinicaActualId = localStorage.getItem('vete_clinica_actual')
    },
  },
})
