"""Client LLM (OpenAI oppure OpenRouter, vedi config.py): embedding (testo + immagini) e chat JSON."""
import base64
import json
import re

import httpx
from openai import AsyncOpenAI

from .config import settings

HEADERS = {"HTTP-Referer": "http://localhost:5173", "X-Title": "Greenathon Camerino"}


def _auth() -> dict:
    return {"Authorization": f"Bearer {settings.api_key}", **HEADERS}


async def _embed(inputs: list, input_type: str | None = None) -> list[list[float]]:
    body = {"model": settings.embedding_model, "input": inputs, "encoding_format": "float"}
    if settings.use_openai:
        body["dimensions"] = settings.embed_dim  # text-embedding-3-*: stessa dimensione della colonna vector(N)
    elif input_type:  # Voyage: "query" per le domande, "document" per i testi indicizzati (migliora il retrieval)
        body["input_type"] = input_type
    async with httpx.AsyncClient(timeout=120) as client:
        r = await client.post(f"{settings.base_url}/embeddings", headers=_auth(), json=body)
        if r.status_code >= 400:
            raise RuntimeError(f"embeddings {r.status_code}: {r.text[:500]}")
        data = r.json()["data"]
    return [[float(x) for x in d["embedding"]] for d in sorted(data, key=lambda d: d["index"])]  # a volte arrivano interi (es. 0)


async def embed_texts(texts: list[str], input_type: str | None = None) -> list[list[float]]:
    """Embedding di testi (batch da 32). Ritorna una lista di vettori (list[float], EMBED_DIM) nello stesso ordine.
    input_type: "document" per i chunk da indicizzare, "query" per le domande."""
    out: list[list[float]] = []
    for i in range(0, len(texts), 32):
        out += await _embed(texts[i : i + 32], input_type)
    return out


async def embed_query(text: str) -> list[float]:
    return (await embed_texts([text], "query"))[0]


async def rerank(query: str, documents: list[str]) -> list[float]:
    """Punteggio di pertinenza (0..1, calibrato) di ogni documento rispetto alla domanda, nello stesso ordine.
    Usa il reranker (RERANK_MODEL) via OpenRouter /rerank. Solleva RuntimeError se non va."""
    if not documents:
        return []
    if settings.use_openai:
        raise RuntimeError("OpenAI non ha un reranker: si usa il coseno")
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(
            f"{settings.openrouter_base_url}/rerank",
            headers=_auth(),
            json={"model": settings.rerank_model, "query": query, "documents": documents},
        )
        if r.status_code >= 400:
            raise RuntimeError(f"rerank {r.status_code}: {r.text[:300]}")
        results = r.json()["results"]
    scores = [0.0] * len(documents)
    for x in results:
        scores[x["index"]] = float(x["relevance_score"])
    return scores


async def embed_image(image_bytes: bytes, mime: str, text: str | None = None) -> list[float]:
    """Embedding multimodale di un'immagine (+ testo opzionale, embedding congiunto). Ritorna un vettore list[float]."""
    if settings.use_openai:  # niente embedding di immagini: si embedda la descrizione (alt + contesto)
        return (await _embed([text or "immagine"]))[0]
    url = f"data:{mime};base64,{base64.b64encode(image_bytes).decode()}"
    parts = []
    if text:
        parts.append({"type": "text", "text": text})
    parts.append({"type": "image_url", "image_url": {"url": url}})
    return (await _embed([{"content": parts}]))[0]


def _parse(raw: str) -> dict:
    raw = raw.strip()
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw)  # alcuni modelli aggiungono i fence markdown
    return json.loads(raw)


async def chat_json(system: str, user: str, schema: dict | None = None, temperature: float = 0.2) -> dict:
    """Chiama l'LLM e ritorna il JSON parsato (dict). Con `schema` usa json_schema, altrimenti json_object.
    Se il JSON non è valido riprova una volta, poi solleva ValueError."""
    client = AsyncOpenAI(
        base_url=settings.base_url,
        api_key=settings.api_key or "missing",
        default_headers=HEADERS,
    )
    if schema:
        response_format = {
            "type": "json_schema",
            "json_schema": {"name": "output", "strict": True, "schema": schema},
        }
    else:
        response_format = {"type": "json_object"}
    last = None
    for _ in range(2):
        resp = await client.chat.completions.create(
            model=settings.chat_model,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            response_format=response_format,
            temperature=temperature,
            # OpenRouter: senza, DeepSeek "pensa" ~1000 token (14s invece di 2s). OpenAI rifiuta il parametro.
            extra_body=None if settings.use_openai else {"reasoning": {"enabled": False}},
        )
        content = resp.choices[0].message.content or ""
        try:
            return _parse(content)
        except json.JSONDecodeError as e:
            last = e
    raise ValueError(f"JSON non valido dall'LLM dopo 2 tentativi: {last}")
