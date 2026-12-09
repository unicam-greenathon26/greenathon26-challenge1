"""Lazy loaders for the local models. Everything runs offline once the models are downloaded."""
from __future__ import annotations
import os
from functools import lru_cache

import numpy as np

from . import config

os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")


def device() -> str:
    import torch
    if os.environ.get("HR_DEVICE"):
        return os.environ["HR_DEVICE"]
    return "mps" if torch.backends.mps.is_available() else ("cuda" if torch.cuda.is_available() else "cpu")


@lru_cache(maxsize=1)
def _embedder():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(config.EMBED_MODEL, device=device())


def embed(texts: list[str], batch_size: int = 16) -> np.ndarray:
    """L2-normalised dense embeddings (cosine similarity = dot product)."""
    if not texts:
        return np.zeros((0, 1024), dtype=np.float32)
    vecs = _embedder().encode(texts, batch_size=batch_size, normalize_embeddings=True, show_progress_bar=False)
    return np.asarray(vecs, dtype=np.float32)


BATCH = int(os.environ.get("HR_BATCH", "16"))      # larger batches were measured slower for long passages on this machine
_RERANK_CACHE: dict[tuple[str, str], float] = {}
_NLI_CACHE: dict[tuple[str, str], np.ndarray] = {}


@lru_cache(maxsize=1)
def _reranker():
    from sentence_transformers import CrossEncoder
    return CrossEncoder(config.RERANK_MODEL, max_length=512, device=device())


def rerank(query: str, passages: list[str]) -> np.ndarray:
    """Cross-encoder relevance in [0, 1]. This is topical relevance, NOT evidence of truth."""
    if not passages:
        return np.zeros(0, dtype=np.float32)
    # Scores are cached per (query, passage) and passages are scored shortest-first, so a batch is padded only to the
    # length of its own longest text. Neither changes what is computed for a pair.
    todo = [p for p in dict.fromkeys(passages) if (query, p) not in _RERANK_CACHE]
    if todo:
        todo.sort(key=len)
        raw = np.asarray(_reranker().predict([(query, p) for p in todo], batch_size=BATCH, show_progress_bar=False), dtype=np.float32)
        raw = raw if (raw.min() >= 0 and raw.max() <= 1) else 1 / (1 + np.exp(-raw))
        if len(_RERANK_CACHE) > 200_000:
            _RERANK_CACHE.clear()
        _RERANK_CACHE.update({(query, p): float(v) for p, v in zip(todo, raw)})
    return np.asarray([_RERANK_CACHE[(query, p)] for p in passages], dtype=np.float32)


@lru_cache(maxsize=1)
def _nli():
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(config.NLI_MODEL)
    model = AutoModelForSequenceClassification.from_pretrained(config.NLI_MODEL).eval()
    dev = device()
    try:
        model.to(dev)
        with torch.no_grad():
            model(**{k: v.to(dev) for k, v in tok("a", "b", return_tensors="pt").items()})
    except Exception:
        dev = "cpu"
        model.to(dev)
    labels = {v.lower(): k for k, v in model.config.id2label.items()}
    order = [labels["entailment"], labels["neutral"], labels["contradiction"]]
    return tok, model, dev, order


def nli(pairs: list[tuple[str, str]], batch_size: int = 16) -> np.ndarray:
    """Natural-language inference. Each pair is (premise = source passage, hypothesis = claim).

    Returns an array of [entailment, neutral, contradiction] probabilities. The model is a
    classifier over the two texts; it has no access to, and makes no use of, any generator's
    self-reported confidence.
    """
    import torch
    if not pairs:
        return np.zeros((0, 3), dtype=np.float32)
    tok, model, dev, order = _nli()
    # Same idea as rerank(): cache per pair, and run the uncached pairs shortest-first so short sentences are not padded
    # to the length of a whole paragraph.
    todo = sorted((pr for pr in dict.fromkeys(pairs) if pr not in _NLI_CACHE), key=lambda pr: len(pr[0]) + len(pr[1]))
    for i in range(0, len(todo), BATCH):
        batch = todo[i:i + BATCH]
        enc = tok([p for p, _ in batch], [h for _, h in batch], truncation=True, max_length=384, padding=True, return_tensors="pt")
        with torch.no_grad():
            logits = model(**{k: v.to(dev) for k, v in enc.items()}).logits.float().cpu()
        probs = torch.softmax(logits, dim=-1).numpy()[:, order].astype(np.float32)
        if len(_NLI_CACHE) > 200_000:
            _NLI_CACHE.clear()
        _NLI_CACHE.update(zip(batch, probs))
    return np.stack([_NLI_CACHE[pr] for pr in pairs]).astype(np.float32)


@lru_cache(maxsize=1)
def _clip_image():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(config.CLIP_IMAGE_MODEL, device=device())


@lru_cache(maxsize=1)
def _clip_text():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(config.CLIP_TEXT_MODEL, device=device())


def clip_embed_images(paths: list[str]) -> np.ndarray:
    from PIL import Image
    imgs = [Image.open(p).convert("RGB") for p in paths]
    return np.asarray(_clip_image().encode(imgs, batch_size=8, normalize_embeddings=True, show_progress_bar=False), dtype=np.float32)


def clip_embed_text(texts: list[str]) -> np.ndarray:
    return np.asarray(_clip_text().encode(texts, normalize_embeddings=True, show_progress_bar=False), dtype=np.float32)


@lru_cache(maxsize=2)
def spacy_nlp(lang: str):
    import spacy
    return spacy.load(config.SPACY_MODELS[lang], disable=["lemmatizer"])
