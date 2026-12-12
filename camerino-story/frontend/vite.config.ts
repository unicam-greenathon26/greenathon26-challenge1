import { readFile, writeFile } from 'node:fs/promises'
import { join } from 'node:path'
import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'
import { defineConfig, loadEnv, type Connect, type Plugin } from 'vite'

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

  // Un solo controllo davanti a tutto, in dev e in preview.
  // - /rag.json: il gioco e la pagina del festival chiedono qui dov'è l'interfaccia dell'archivio ("Open the full
  //   tool"); come nel loro serve.py, l'indirizzo si dà solo a chi apre la pagina da questo computer.
  // - Dietro un tunnel pubblico (cloudflared, ngrok) le richieste arrivano da questo computer ma con X-Forwarded-For:
  //   sono visitatori esterni. A loro niente admin (non ha password) e poche domande alla volta
  //   (ogni risposta è una chiamata a pagamento all'LLM).
  const LOCAL = ['127.0.0.1', '::1', '::ffff:127.0.0.1']
  const MAX_ASKING = 6
  let asking = 0
  const gate: Connect.NextHandleFunction = (req, res, next) => {
    const url = req.url ?? ''
    // Keep relative imports rooted in each static app, even on a short URL.
    const app = url.match(/^\/(game|festival)\/?(\?.*)?$/)
    if (app && (req.method === 'GET' || req.method === 'HEAD')) {
      res.writeHead(302, { Location: `/${app[1]}/index.html${app[2] ?? ''}` })
      res.end()
      return
    }
    const outside =
      !!req.headers['x-forwarded-for'] || !!req.headers['cf-connecting-ip'] || !LOCAL.includes(req.socket.remoteAddress ?? '')
    const json = (status: number, body: unknown) => {
      res.statusCode = status
      res.setHeader('Content-Type', 'application/json')
      res.end(JSON.stringify(body))
    }
    if (url.split('?')[0] === '/rag.json') return json(200, { base: outside ? null : RAG })
    if (outside && /^\/(api\/)?admin(\/|\?|$)/.test(url)) return json(404, { detail: 'Not Found' })
    if (outside && req.method === 'POST' && url.startsWith('/api/')) {
      if (asking >= MAX_ASKING) {
        return json(429, { error: 'busy', detail: 'Many people are asking right now. Try again in a few seconds.' })
      }
      asking++
      res.once('close', () => asking--)
    }
    next()
  }
  const gatePlugin: Plugin = {
    name: 'camerino-gate',
    configureServer: (server) => void server.middlewares.use(gate),
    configurePreviewServer: (server) => void server.middlewares.use(gate),
  }

  // Vite copies both standalone experiences verbatim. Mark only their deployed
  // copies so they never send questions to a server on the shared Pages domain.
  const pages: Plugin = {
    name: 'camerino-pages',
    apply: 'build',
    async writeBundle({ dir }) {
      if (!dir) throw new Error('Missing output directory for Pages')
      for (const app of ['game', 'festival']) {
        const path = join(dir, app, 'index.html')
        const html = await readFile(path, 'utf8')
        const marked = html.replace('<html ', '<html data-archive="saved" ')
        if (html === marked) throw new Error('Missing HTML root in ' + app)
        await writeFile(path, marked)
      }
      await writeFile(join(dir, '.nojekyll'), '')
    },
  }

  return {
    plugins: [vue(), tailwindcss(), gatePlugin, mode === 'pages' && pages],
    server: {
      // indirizzi dei tunnel pubblici da cui il sito può essere aperto (vale anche per `vite preview`)
      allowedHosts: ['.ngrok-free.dev', '.ngrok-free.app', '.ngrok.app', '.ngrok.dev', '.trycloudflare.com', '.lhr.life'],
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
