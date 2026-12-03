"""Dati di prova per sviluppare la storia mentre il crawling (task 01) non ha ancora caricato nulla.
Uso: cd backend && uv run python scripts/seed_dev.py        (serve OPENROUTER_API_KEY per gli embedding)
Per toglierli: uv run python scripts/seed_dev.py --clean
I testi sono segnaposto brevi, NON contenuti verificati: servono solo a provare il flusso."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db import get_conn  # noqa: E402
from app.llm import embed_texts  # noqa: E402

ROOT_URL = "https://seed.invalid/dev"

PAGES = [
    ("Rocca dei Borgia (dati di prova)", "https://seed.invalid/dev/rocca", [
        "La Rocca dei Borgia, detta anche Rocca Borgesca, domina Camerino dall'alto. Fu fatta costruire da Cesare Borgia nel 1503 sul punto piu' alto della citta'.",
        "Dalla Rocca si vede un ampio panorama sulla valle e sui Monti Sibillini. Il percorso lungo le mura e' adatto a una passeggiata.",
    ]),
    ("Palazzo Ducale (dati di prova)", "https://seed.invalid/dev/palazzo-ducale", [
        "Il Palazzo Ducale di Camerino fu residenza della famiglia da Varano. Oggi ospita il Rettorato dell'Universita' di Camerino.",
        "Il cortile del Palazzo Ducale e' aperto ai visitatori negli orari di ufficio e si puo' ammirare il portico rinascimentale.",
    ]),
    ("Corsa alla Spada e Palio (dati di prova)", "https://seed.invalid/dev/palio", [
        "La Corsa alla Spada e Palio e' una rievocazione storica che si svolge a Camerino a fine maggio, con sfilate in costume e gare tra i terzieri.",
    ]),
]


def clean():
    with get_conn() as conn:
        conn.execute("DELETE FROM sources WHERE root_url = %s", (ROOT_URL,))
    print("seed rimosso")


async def main():
    if "--clean" in sys.argv:
        return clean()
    clean()
    texts = [c for _, _, chunks in PAGES for c in chunks]
    vecs = iter(await embed_texts(texts))
    with get_conn() as conn:
        sid = conn.execute("INSERT INTO sources (root_url, status) VALUES (%s, 'done') RETURNING id",
                           (ROOT_URL,)).fetchone()["id"]
        for title, url, chunks in PAGES:
            pid = conn.execute("INSERT INTO pages (source_id, url, title, text) VALUES (%s,%s,%s,%s) RETURNING id",
                               (sid, url, title, "\n".join(chunks))).fetchone()["id"]
            for n, c in enumerate(chunks):
                conn.execute("INSERT INTO chunks (page_id, ord, content, embedding) VALUES (%s,%s,%s,%s)",
                             (pid, n, c, next(vecs)))
    print(f"inserite {len(PAGES)} pagine e {len(texts)} chunk di prova")


if __name__ == "__main__":
    asyncio.run(main())
