# Camerino — Corsa alla Spada e Palio

An interactive digital humanities experience about Camerino, Italy, its history, and the Corsa alla Spada e Palio. The merged application combines a bilingual 3D story page, a Gemini-powered archive Q&A service, and a standalone fieldwork tool with a quiz and live analytics.

## Run the merged application on Windows

You need Python 3.9 or later. No Python packages need to be installed; the servers use the standard library.

### 1. Configure Gemini (optional)

Live Gemini answers require a Google AI Studio API key. Without a key, the RAG server still starts and serves its local fallback answer.

From the repository folder, create `.env` if you do not already have one:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Open `.env` and replace the example value with your key:

```text
GEMINI_API_KEY=your_api_key
```

Keep the key private. `.env` is excluded from Git.

### 2. Start the archive/RAG server

Open a PowerShell terminal in the repository folder and run:

```powershell
python rag_server.py
```

This starts the RAG service at <http://127.0.0.1:8000>. Keep this terminal open. The standalone **Archive RAG & Youth Quiz** and **Fieldwork & Jury Analytics** tool is available at that address. Its telemetry is saved locally in `field_telemetry.json`; use **Download CSV for Presentation** to export interactions.

### 3. Start the 3D story page

Open a second PowerShell terminal in the repository folder and run:

```powershell
python frontend\serve.py
```

Open the address printed by the server, normally <http://127.0.0.1:7426>. This serves the bilingual story page and relays its archive questions to the RAG server on port 8000.

Stop either server with **Ctrl+C** in its terminal.

## What runs where

| Address | Application |
| --- | --- |
| `http://127.0.0.1:7426` | Bilingual story page and 3D Camerino experience (`frontend/`) |
| `http://127.0.0.1:8000` | Full archive/quiz/fieldwork tool and RAG API (`rag_server.py`) |

Start the RAG server before asking archive questions from the story page. The full tool and its profile/analytics features are served directly from port 8000.

The root `server.mjs` is a separate Express demo on port 3000; it is not required for the merged Python + frontend application. There is no `npm start` script for the merged application.

## RAG and fieldwork endpoints

The RAG server provides:

* `GET /api/stats` and `POST /api/ask` for the story page's archive client.
* `POST /api/telemetry` to record profile, question, and quiz events.
* `GET /api/analytics` for aggregated fieldwork statistics and recent events.
* `GET /api/export.csv` to download all recorded interactions.

Gemini model discovery uses the models available to the configured API key and caches the selected supported Flash model in memory. The telemetry file is local field-testing data and should not be shared or committed unless intended.

## Main project files

* `frontend/index.html` — story page.
* `frontend/js/` — story page behavior, including the archive client.
* `frontend/serve.py` — static frontend server and API relay.
* `rag_server.py` — Gemini RAG API, full tool UI, telemetry, analytics, and CSV export.
* `public/` — assets for the separate Express demo.
