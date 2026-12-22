<script setup lang="ts">
definePageMeta({ middleware: ['auth', 'admin'] })
await navigateTo('/admin/moderacion', { replace: true })
</script>

<template>
  <main class="pagina"><p class="mensaje">Cargando…</p></main>
</template>
