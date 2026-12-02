import { fileURLToPath, URL } from 'node:url'

import { defineConfig, loadEnv } from 'vite'
import vue from '@vitejs/plugin-vue'
import vueDevTools from 'vite-plugin-vue-devtools'
import tailwindcss from '@tailwindcss/vite'
import basicSsl from '@vitejs/plugin-basic-ssl'

// https://vite.dev/config/
export default defineConfig(({ mode }) => {
  // `npm run dev:movil` arranca en modo "movil": HTTPS + expuesto en la red local.
  // El micrófono (getUserMedia) solo funciona en contextos seguros (HTTPS o localhost),
  // así que para probar desde el teléfono es imprescindible servir por HTTPS.
  const isMobileDev = mode === 'movil'

  // En desarrollo el front llama a `/api/...` y Vite lo reenvía al backend local.
  // Así no hay CORS ni contenido mixto (página HTTPS en el móvil → backend HTTP).
  const env = loadEnv(mode, process.cwd(), '')
  const backendUrl = env.VITE_BACKEND_URL || 'http://127.0.0.1:8000'

  return {
    plugins: [vue(), vueDevTools(), tailwindcss(), ...(isMobileDev ? [basicSsl()] : [])],
    server: {
      host: isMobileDev,
      proxy: {
        '/api': {
          target: backendUrl,
          changeOrigin: true,
          rewrite: (path) => path.replace(/^\/api/, ''),
        },
      },
    },
    resolve: {
      alias: {
        '@': fileURLToPath(new URL('./src', import.meta.url)),
      },
    },
  }
})
