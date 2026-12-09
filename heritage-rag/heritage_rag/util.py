"""Small shared helpers: hashing, JSONL I/O, text normalisation, language detection, sentence splitting."""
from __future__ import annotations
import hashlib
import json
import re
import unicodedata
from pathlib import Path
from typing import Iterable, Iterator

import snowballstemmer

_STEM = {"it": snowballstemmer.stemmer("italian"), "en": snowballstemmer.stemmer("english")}


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while block := fh.read(chunk):
            h.update(block)
    return h.hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    if not Path(path).exists():
        return []
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def write_jsonl(path: Path, rows: Iterable[dict]) -> int:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with open(path, "w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            n += 1
    return n


def read_json(path: Path, default=None):
    if not Path(path).exists():
        return default
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def write_json(path: Path, obj) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1)


def clean_text(text: str) -> str:
    """Unicode-normalise and collapse whitespace. Never rewrites words: source wording is preserved."""
    text = unicodedata.normalize("NFC", text or "")
    text = text.replace("­", "").replace("​", "")
    text = re.sub(r"[ \t ]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    return text.strip()


def strip_accents(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn")


def fold(text: str) -> str:
    """Case/accents/punctuation-insensitive key for matching and de-duplication."""
    text = strip_accents(text.lower())
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r" +", " ", text).strip()


_IT_STOP = set("""il lo la i gli le un una uno di a da in con su per tra fra e ed o che non si del della dello dei degli
delle al alla allo ai agli alle dal dalla dallo dai dagli dalle nel nella nello nei negli nelle sul sulla sullo sui sugli sulle
è sono era erano fu come anche più ma se ha hanno questo questa questi queste quello quella suo sua suoi sue loro ne ci vi
dove quando cui chi cosa essere stato stata stati state sia ad oggi ogni tutti tutte tutto tutta""".split())
_EN_STOP = set("""the a an of to in and or is are was were be been by for with on at from as that this these those it its
which who whom whose not but if has have had their his her they them he she we you i do does did can could will would
there here than then also into over under about between through during each all any both more most other some such
what when where how why""".split())
STOPWORDS = {"it": _IT_STOP, "en": _EN_STOP}


def detect_lang(text: str) -> str:
    """Tiny Italian/English detector based on function-word counts. Returns 'it', 'en' or 'und'."""
    words = re.findall(r"[a-zà-ÿ']+", text.lower())
    if not words:
        return "und"
    it = sum(w in _IT_STOP for w in words)
    en = sum(w in _EN_STOP for w in words)
    if it == en == 0:
        return "und"
    if it >= en * 1.3:
        return "it"
    if en >= it * 1.3:
        return "en"
    return "it" if re.search(r"[àèéìòù]", text.lower()) else "en"


_ABBREV = r"(?:dott|prof|sig|sigg|sec|ecc|etc|pp|p|n|nr|fig|figg|tav|art|artt|cfr|vol|ca|c|s|ss|st|mr|mrs|dr|vs|no|ed|eds|es|ing|arch|avv|loc|tel|cell|m|a\.s\.d|a\.c|d\.c|e\.g|i\.e|jan|feb|apr|aug|sept|oct|nov|dec|fr|bro|ibid|cit|ff|ivi|mss|[A-Z])"
_SENT_SPLIT = re.compile(r"(?<=[.!?…])[\"”»)\]]*\s+(?=[\"“«(\[]?[A-ZÀ-Ý0-9])")


def split_sentences(text: str) -> list[str]:
    """Rule-based sentence splitter for Italian/English that respects common abbreviations."""
    text = re.sub(r"\s*\n\s*", " ", text.strip())
    if not text:
        return []
    out, buf = [], ""
    for part in _SENT_SPLIT.split(text):
        cand = (buf + " " + part).strip() if buf else part
        tail = cand.rstrip("\"”»)] ")
        # do not split after an abbreviation or a single initial ("M. Pascucci", "C. Folchi")
        if re.search(r"(?:^|[\s(\[])" + _ABBREV + r"\.$", tail, flags=re.I):
            buf = cand
            continue
        out.append(cand)
        buf = ""
    if buf:
        out.append(buf)
    return [s.strip() for s in out if s.strip()]


def tokenize(text: str, lang: str | None = None) -> list[str]:
    """Stemmed, accent-folded tokens for BM25. Tokens are stemmed with both stemmers' language."""
    lang = lang if lang in _STEM else detect_lang(text)
    if lang not in _STEM:
        lang = "it"
    words = re.findall(r"[a-z0-9]+", strip_accents(text.lower()))
    stop = _IT_STOP | _EN_STOP
    return [_STEM[lang].stemWord(w) for w in words if w not in stop and len(w) > 1]


def content_tokens(text: str) -> list[str]:
    """Unstemmed, folded content words (used for coverage checks)."""
    stop = _IT_STOP | _EN_STOP
    return [w for w in re.findall(r"[a-z0-9]+", strip_accents(text.lower())) if w not in stop and len(w) > 1]


def chunked(seq: list, n: int) -> Iterator[list]:
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


def slugify(text: str, maxlen: int = 48) -> str:
    return re.sub(r"_+", "_", re.sub(r"[^a-z0-9]+", "_", strip_accents(text.lower()))).strip("_")[:maxlen]
