const polling = process.env.WATCH_POLLING === 'true'

export default defineNuxtConfig({
  compatibilityDate: '2026-10-01',
  devtools: { enabled: false },

  css: ['~/assets/main.css'],

  app: {
    head: {
      htmlAttrs: { lang: 'ru' },
      title: 'Студенческая афиша',
      titleTemplate: '%s · WEB-ОИС',
      link: [{ rel: 'icon', type: 'image/svg+xml', href: '/favicon.svg' }],
    },
  },

  runtimeConfig: {
    apiInternalUrl: process.env.API_INTERNAL_URL ?? 'http://localhost:8000',
    public: {
      siteUrl: 'http://localhost:3000',
    },
  },

  routeRules: {
    // штатный прокси h3 не обрывает upstream при закрытии вкладки, поэтому
    // SSE (/api/live/**) идёт через server/routes/api/live, а остальные API — через прокси
    '/api/auth/**': { proxy: `${process.env.API_INTERNAL_URL ?? 'http://localhost:8000'}/api/auth/**` },
    '/api/events/**': { proxy: `${process.env.API_INTERNAL_URL ?? 'http://localhost:8000'}/api/events/**` },
    '/api/me/**': { proxy: `${process.env.API_INTERNAL_URL ?? 'http://localhost:8000'}/api/me/**` },
    '/api/clubs/**': { proxy: `${process.env.API_INTERNAL_URL ?? 'http://localhost:8000'}/api/clubs/**` },
    '/api/rooms': { proxy: `${process.env.API_INTERNAL_URL ?? 'http://localhost:8000'}/api/rooms` },
    '/api/health': { proxy: `${process.env.API_INTERNAL_URL ?? 'http://localhost:8000'}/api/health` },
  },

  vite: polling ? { server: { watch: { usePolling: true, interval: 300 } } } : {},
  watchers: polling ? { chokidar: { usePolling: true, interval: 300 } } : {},
})
