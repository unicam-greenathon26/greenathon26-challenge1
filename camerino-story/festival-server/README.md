# festival-server

Snapshot of `rag_server.py`, `quiz_bank.json` and `.env.example` from
https://github.com/unicam-greenathon26/greenathon26-challenge1 at commit `04d9df1` (main, 2026-12-03).
Its page lives in `frontend/public/festival/` and opens from the Festival switch on the start page.

One change from the original: the system prompt now tells the model to answer in the language of the question.

Run it (no dependencies; put `GEMINI_API_KEY` in `festival-server/.env`, otherwise it answers from its built-in English fallback):

    RAG_PORT=8002 python3 festival-server/rag_server.py     # questions, quiz and dashboard on http://127.0.0.1:8002

To make the game and the Festival page ask this server instead of the Heritage RAG: `RAG_URL=http://localhost:8002 npm run dev`.
