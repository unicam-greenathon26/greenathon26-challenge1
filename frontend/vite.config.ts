import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'
import { defineConfig } from 'vite'

// Backend FastAPI di Camerino Story (storie, admin, immagini).
const BACKEND = process.env.VITE_API_TARGET ?? 'http://localhost:8000'
// Archivio Heritage RAG interrogato dal gioco (public/game): solo /api/ask, /api/search, /api/stats.
// Anche lui parte sulla 8000: per tenerli accesi insieme sposta uno dei due,
// es. backend sulla 8001 e `VITE_API_TARGET=http://localhost:8001 npm run dev`.
const RAG = process.env.RAG_URL ?? 'http://localhost:8000'

export default defineConfig({
  plugins: [vue(), tailwindcss()],
  server: {
    proxy: {
      // le regole del gioco prima di '/api': vince la prima che combacia
      '/api/ask': RAG,
      '/api/search': RAG,
      '/api/stats': RAG,
      '/api': BACKEND,
      '/images': BACKEND,
    },
  },
})
