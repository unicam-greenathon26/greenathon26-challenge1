# Running the full project

Three parts, each self-contained in its own folder. The rest of this repository (Gemini RAG, quiz bank, jury dashboard) is unchanged.

| Folder | What it is | Port |
|---|---|---|
| `camerino-story/` | **The front door.** Ask about any place in Camerino; answers come only from verified local pages. Its **Kids** switch opens the 3D town game (`/game/`), its **Festival** switch the 3D photo story (`/festival/`). | 5173 (site), 8001 (backend) |
| `heritage-rag/` | The archive behind Kids and Festival: hybrid search, then every sentence of an answer is checked against the sources and labelled green / orange / red. | 8000 |
| `landing-3d/` | Standalone version of the scroll-through landing page and walkable town. | 8642 |

## Start

```bash
# 1. Heritage RAG (first time: installs Python 3.12 deps and ~6 GB of local models)
cd heritage-rag && ./run.sh serve        # the knowledge base in data/processed is already built

# 2. Camerino Story: database, backend, site
cd camerino-story
cp .env.example .env && echo "OPENAI_API_KEY=sk-..." >> .env   # your OpenAI key
docker compose up -d db
docker cp backup/greenathon-20261209-1648-openai.dump $(docker compose ps -q db):/tmp/db.dump
docker compose exec db pg_restore -U greenathon -d greenathon --clean --if-exists /tmp/db.dump
cd backend && uv sync && uv run uvicorn app.main:app --port 8001
cd ../frontend && npm install && VITE_API_TARGET=http://localhost:8001 RAG_URL=http://localhost:8000 npm run dev
```

Open http://localhost:5173.

## Notes

- Restore `greenathon-20261209-1648-openai.dump`, not the older `…20261203-0053.dump`: the older one holds Voyage vectors, and with
  an OpenAI key every answer would be "I'm not sure".
- `heritage-rag/data/processed/` is committed because the research dataset archive (`Camerino_Official_RAG_Dataset.zip`) is not
  in the repository. With both archives in `heritage-rag/`, `./run.sh build` rebuilds everything, including the Graph tab,
  entity list and image search, which are empty in this snapshot.
