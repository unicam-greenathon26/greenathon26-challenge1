import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'
import { defineConfig, loadEnv, type Plugin } from 'vite'

export default defineConfig(({ mode }) => {
  // Gli indirizzi si possono dare dalla shell oppure in un file .env di Vite (es. .env.development.local):
  // vince la shell.
  const env = loadEnv(mode, process.cwd(), '')
  // Backend FastAPI di Camerino Story (storie, admin, immagini).
  const BACKEND = process.env.VITE_API_TARGET ?? env.VITE_API_TARGET ?? 'http://localhost:8000'
  // Archivio (Heritage RAG) interrogato dal gioco e dalla pagina del festival (public/game, public/festival):
  // solo /api/ask, /api/search, /api/stats.
  // Anche lui parte sulla 8000: per tenerli accesi insieme sposta uno dei due,
  // es. backend sulla 8001 e `VITE_API_TARGET=http://localhost:8001 npm run dev`.
  const RAG = process.env.RAG_URL ?? env.RAG_URL ?? 'http://localhost:8000'

  // Il gioco e la pagina del festival chiedono a /rag.json dov'è l'interfaccia dell'archivio ("Open the full tool").
  // Come nel loro serve.py: l'indirizzo si dà solo a chi apre la pagina da questo computer.
  const ragJson: Plugin = {
    name: 'rag-json',
    configureServer(server) {
      server.middlewares.use('/rag.json', (req, res) => {
        const local = ['127.0.0.1', '::1', '::ffff:127.0.0.1'].includes(req.socket.remoteAddress ?? '')
        res.setHeader('Content-Type', 'application/json')
        res.end(JSON.stringify({ base: local ? RAG : null }))
      })
    },
  }

  return {
    plugins: [vue(), tailwindcss(), ragJson],
    server: {
      proxy: {
        // le regole dell'archivio prima di '/api': vince la prima che combacia
        '/api/ask': RAG,
        '/api/search': RAG,
        '/api/stats': RAG,
        '/api': BACKEND,
        '/images': BACKEND,
        '/admin': BACKEND,
      },
    },
  }
})
