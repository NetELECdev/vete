export default defineNuxtConfig({
  compatibilityDate: '2025-07-15',
  ssr: true,
  devtools: { enabled: false },
  modules: ['@pinia/nuxt', '@vite-pwa/nuxt'],
  css: ['~/assets/css/tokens.css', '~/assets/css/base.css'],

  runtimeConfig: {
    public: {
      apiBase: 'http://localhost:8000/api/v1',
      supabaseUrl: '',
      supabaseAnonKey: '',
      privacidadResponsable: '',
      privacidadEmail: '',
    },
  },

  nitro: {
    preset: 'static',
    prerender: { crawlLinks: false, routes: ['/', '/intro', '/explorar', '/guias', '/alimentos', '/perdidas', '/adopciones', '/campanas', '/aprender', '/lugares', '/memorial', '/asistente', '/privacidad', '/200.html'] },
  },

  app: {
    head: {
      htmlAttrs: { lang: 'es-AR' },
      title: 'Vete',
      meta: [
        { name: 'viewport', content: 'width=device-width, initial-scale=1, viewport-fit=cover' },
        { name: 'description', content: 'Turnos, historia clínica y vacunas de tu veterinaria.' },
        { name: 'theme-color', content: '#FBF7EC', media: '(prefers-color-scheme: light)' },
        { name: 'theme-color', content: '#0F1410', media: '(prefers-color-scheme: dark)' },
      ],
      link: [{ rel: 'icon', type: 'image/svg+xml', href: '/icono.svg' }],
      script: [
        {
          innerHTML:
            "try{var t=localStorage.getItem('vete_tema')||(matchMedia('(prefers-color-scheme: dark)').matches?'oscuro':'claro');document.documentElement.dataset.tema=t;}catch(e){}",
          tagPosition: 'head',
        },
      ],
    },
  },

  pwa: {
    registerType: 'autoUpdate',
    manifest: {
      name: 'Vete',
      short_name: 'Vete',
      description: 'Turnos, historia clínica y vacunas de tu veterinaria.',
      lang: 'es-AR',
      start_url: '/intro',
      display: 'standalone',
      background_color: '#F4F9EF',
      theme_color: '#274E13',
      icons: [
        { src: '/icono-192.png', sizes: '192x192', type: 'image/png', purpose: 'any' },
        { src: '/icono-512.png', sizes: '512x512', type: 'image/png', purpose: 'any' },
        { src: '/icono-maskable-512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' },
      ],
    },
    workbox: {
      navigateFallback: '/200.html',
      globPatterns: ['**/*.{js,css,html,png,svg,ico,webmanifest}'],
    },
    devOptions: { enabled: false },
  },
})
