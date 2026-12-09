"""Controllo una tantum del contratto con OpenRouter. Uso (da backend/): uv run python scripts/smoke_openrouter.py"""
import asyncio
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PIL import Image

from app.config import settings
from app.llm import chat_json, embed_image, embed_texts


async def main():
    print("embed model:", settings.embedding_model, "| llm:", settings.chat_model)
    v = (await embed_texts(["Rocca di Camerino"]))[0]
    print("testo  -> dim", len(v))

    buf = io.BytesIO()
    Image.new("RGB", (128, 128), (200, 40, 40)).save(buf, "PNG")
    v2 = await embed_image(buf.getvalue(), "image/png", "quadrato rosso")
    print("immagine -> dim", len(v2))

    if len(v) != settings.embed_dim or len(v2) != settings.embed_dim:
        print(f"ATTENZIONE: dimensione diversa da EMBED_DIM={settings.embed_dim}: aggiorna schema.sql (vector(N)) e .env")

    schema = {
        "type": "object",
        "properties": {"capitale": {"type": "string"}},
        "required": ["capitale"],
        "additionalProperties": False,
    }
    out = await chat_json("Rispondi solo in JSON.", "Qual e' la capitale d'Italia?", schema)
    print("chat_json ->", out)


asyncio.run(main())
