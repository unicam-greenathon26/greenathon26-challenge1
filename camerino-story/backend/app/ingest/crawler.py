"""Crawler BFS: stesso host, rispetta robots.txt, max 3 richieste concorrenti e 0,5 s di pausa per dominio.

Oltre ai link della pagina usa la sitemap del sito (se c'è) per non perdere pagine, scarta i duplicati
(URL canonico e testo identico), non indicizza le pagine elenco (archivi, categorie, paginazione: mescolano
più luoghi in un solo testo e confondono fatti e immagini) e sui siti enciclopedici (Wikipedia) tiene solo
le voci che parlano davvero dell'argomento della pagina radice (niente "Codice di avviamento postale").
"""
import asyncio
import hashlib
import logging
import re
import time
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from urllib.robotparser import RobotFileParser

import httpx

from ..config import settings
from .extract import extract_page

log = logging.getLogger("ingest.crawler")

PAUSE = 0.5
TIMEOUT = 40  # turismo.comune.camerino.mc.it risponde in ~6s e a volte va in timeout
CONCURRENCY = 3
SKIP_EXT = re.compile(
    r"\.(pdf|jpe?g|png|gif|webp|svg|ico|bmp|tiff?|zip|rar|7z|gz|tar|mp[34]|avi|mov|wmv|webm|"
    r"docx?|xlsx?|pptx?|odt|ods|csv|xml|json|js|css|woff2?|ttf|eot|rss|atom)$",
    re.I,
)
SKIP_PATH = re.compile(
    r"(login|logout|signin|wp-admin|wp-login|wp-json|/search|/cerca|ricerca|/print|stampa|/feed|/rss|/tag/|/author/|"
    r"/attachment/|/amp/?$|privacy|cookie|note-legali|termini-e-condizioni|condizioni-d-uso|accessibilita|"
    r"mappa-del-sito|/sitemap|/carrello|/cart|/checkout|/my-account)", re.I)
SKIP_QUERY = re.compile(r"(^|&)(s|q|search|print|format=print|output=print|action|feed|replytocom|share)(=|&|$)", re.I)
TRACKING = re.compile(r"^(utm_.*|fbclid|gclid|mc_.*|ref|sessionid|phpsessid)$", re.I)
# pagine elenco: si seguono i loro link ma non si indicizzano
LISTING_PATH = re.compile(
    r"/(page|pagina)/\d+/?$|/(category|categoria|categorie|tag|author|autore|archivio|archive)/|/\d{4}/(\d{2}/)?$", re.I)
LISTING_TITLE = re.compile(r"^(archivi|archivio|categoria|category|tag|tutti gli|tutte le|elenco|risultati)\b", re.I)
ENCYCLOPEDIC = re.compile(r"(^|\.)(wikipedia|wikivoyage|wikimedia|wikidata)\.org$")
TOPIC_MIN_MENTIONS = 3
SITEMAP_MAX_URLS = 3000

_last: dict[str, float] = {}
_locks: dict[str, asyncio.Lock] = {}


async def polite(host: str):
    """Aspetta finché sono passati PAUSE secondi dall'ultima richiesta a questo host."""
    lock = _locks.setdefault(host, asyncio.Lock())
    async with lock:
        wait = _last.get(host, 0) + PAUSE - time.monotonic()
        if wait > 0:
            await asyncio.sleep(wait)
        _last[host] = time.monotonic()


def bare_host(url: str) -> str:
    h = (urlsplit(url).hostname or "").lower()
    return h[4:] if h.startswith("www.") else h


def normalize(url: str) -> str | None:
    """URL pulito (senza fragment e tracking), oppure None se non è http(s)."""
    try:
        p = urlsplit(url.strip())
    except ValueError:
        return None
    if p.scheme not in ("http", "https") or not p.hostname:
        return None
    q = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True) if not TRACKING.match(k)]
    path = p.path or "/"
    netloc = p.hostname.lower() + (f":{p.port}" if p.port else "")
    return urlunsplit((p.scheme, netloc, path, urlencode(q), ""))


def wanted(url: str, root_host: str, include_prefix: str | None) -> bool:
    p = urlsplit(url)
    if bare_host(url) != root_host:
        return False
    if ENCYCLOPEDIC.search(root_host):
        # solo voci: niente File:, Categoria:, Speciale:, Discussione:, index.php?action=...
        if not p.path.startswith("/wiki/") or ":" in p.path[6:] or p.query:
            return False
    if SKIP_EXT.search(p.path) or SKIP_PATH.search(p.path) or SKIP_QUERY.search(p.query):
        return False
    if include_prefix and not _prefix_ok(url, include_prefix):
        return False
    return True


def _prefix_ok(url: str, prefix: str) -> bool:
    def strip(u):
        return re.sub(r"^https?://(www\.)?", "", u.strip().lower())
    return strip(url).startswith(strip(prefix))


def is_listing(url: str, title: str) -> bool:
    return bool(LISTING_PATH.search(urlsplit(url).path) or LISTING_TITLE.match(title or ""))


def _topic(title: str) -> str:
    """'Camerino (Italia)' -> 'camerino': il soggetto della pagina radice."""
    return re.sub(r"\s*\(.*?\)\s*", " ", title or "").strip().lower()


def on_topic(data: dict, topic: str) -> bool:
    if not topic:
        return True
    return topic in data["title"].lower() or data["text"].lower().count(topic) >= TOPIC_MIN_MENTIONS


async def _robots(client: httpx.AsyncClient, url: str, cache: dict) -> RobotFileParser | None:
    p = urlsplit(url)
    key = p.netloc
    if key not in cache:
        rp = RobotFileParser()
        try:
            await polite(bare_host(url))
            r = await client.get(f"{p.scheme}://{p.netloc}/robots.txt")
            if r.status_code == 200:
                rp.parse(r.text.splitlines())
                cache[key] = rp
            else:
                cache[key] = None  # nessun robots.txt: tutto permesso
        except Exception as e:
            log.warning("robots.txt non leggibile per %s: %s", key, e)
            cache[key] = None
    return cache[key]


def _locs(xml: str) -> list[str]:
    return [m.strip() for m in re.findall(r"<loc>\s*(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?\s*</loc>", xml, re.S)]


async def _sitemap_urls(client: httpx.AsyncClient, root: str, rp: RobotFileParser | None) -> list[str]:
    """URL dalle sitemap (quelle dichiarate in robots.txt, altrimenti i percorsi standard). Segue le sitemap index."""
    p = urlsplit(root)
    base = f"{p.scheme}://{p.netloc}"
    declared = list((rp.site_maps() if rp else None) or [])
    queue = declared or [f"{base}/wp-sitemap.xml", f"{base}/sitemap_index.xml", f"{base}/sitemap.xml"]
    urls: list[str] = []
    seen_maps: set[str] = set()
    while queue and len(seen_maps) < 40 and len(urls) < SITEMAP_MAX_URLS:
        sm = queue.pop(0)
        if sm in seen_maps:
            continue
        seen_maps.add(sm)
        try:
            if not rp or rp.can_fetch(settings.osm_user_agent, sm):
                await polite(bare_host(sm))
                r = await client.get(sm)
            else:
                continue
            if r.status_code != 200 or "<" not in r.text[:300]:
                continue
        except Exception as e:
            log.info("sitemap non leggibile %s: %r", sm, e)
            continue
        if "<sitemapindex" in r.text:
            # le sitemap di tassonomie/utenti contengono solo pagine elenco
            queue = [u for u in _locs(r.text) if not re.search(r"(taxonom|categor|tag|user|author)", u, re.I)] + queue
        else:
            urls += _locs(r.text)
            if not declared:
                break  # trovata una sitemap standard: le altre sono alternative alla stessa
    return urls[:SITEMAP_MAX_URLS]


async def crawl(root_url: str, max_depth: int = 3, max_pages: int = 150, include_prefix: str | None = None, on_found=None):
    """Async generator: per ogni pagina utile produce il dict di extract_page + {url}
    (title, site_name, description, published, sections, text, images, ...).
    on_found(n) viene chiamata quando cambia il numero di URL scoperti (max max_pages)."""
    root = normalize(root_url)
    if not root:
        raise ValueError(f"URL non valido: {root_url}")
    root_host = bare_host(root)
    ua = settings.osm_user_agent
    robots_cache: dict = {}
    seen = {root}
    level = [root]
    fetched = 0
    sem = asyncio.Semaphore(CONCURRENCY)
    encyclopedic = bool(ENCYCLOPEDIC.search(root_host))
    topic = ""  # solo per i siti enciclopedici: soggetto della pagina radice
    done_urls: set[str] = set()    # URL finali e canonici già indicizzati
    text_hashes: set[str] = set()  # testi già indicizzati (stessa pagina sotto URL diversi)
    sitemap: list[str] = []

    async with httpx.AsyncClient(headers={"User-Agent": ua}, timeout=TIMEOUT, follow_redirects=True) as client:

        async def fetch(url: str):
            async with sem:
                try:
                    rp = await _robots(client, url, robots_cache)
                    if rp and not rp.can_fetch(ua, url):
                        log.info("vietato da robots.txt: %s", url)
                        return url, None
                    await polite(bare_host(url))
                    r = await client.get(url)
                    if r.status_code != 200:
                        log.info("HTTP %s: %s", r.status_code, url)
                        return url, None
                    if "html" not in r.headers.get("content-type", "").lower():
                        return url, None
                    final = str(r.url)
                    if bare_host(final) != root_host:
                        return url, None
                    return url, (final, r.text)
                except Exception as e:
                    log.warning("errore su %s: %r", url, e)
                    return url, None

        if max_depth >= 1 and not encyclopedic:
            try:
                rp = await _robots(client, root, robots_cache)
                for u in await _sitemap_urls(client, root, rp):
                    n = normalize(u)
                    if n and n not in seen and wanted(n, root_host, include_prefix) and not LISTING_PATH.search(urlsplit(n).path):
                        sitemap.append(n)
                sitemap = list(dict.fromkeys(sitemap))
                log.info("sitemap di %s: %d URL utili", root_host, len(sitemap))
            except Exception as e:
                log.warning("sitemap saltata per %s: %r", root_host, e)

        for depth in range(max_depth + 1):
            if depth == 1 and sitemap:
                # prima i link della radice (menu, pagine principali), poi il resto della sitemap
                extra = [u for u in sitemap if u not in seen]
                level += extra
                seen.update(extra)
                if on_found:
                    on_found(min(len(seen), max_pages))
            if not level or fetched >= max_pages:
                break
            batch = level[: max_pages - fetched]
            fetched += len(batch)
            next_level: list[str] = []
            for fut in asyncio.as_completed([fetch(u) for u in batch]):
                url, res = await fut
                if res is None:
                    continue
                final, html = res
                try:
                    data = extract_page(html, final)
                except Exception as e:
                    log.warning("estrazione fallita su %s: %r", url, e)
                    continue
                if encyclopedic:
                    if depth == 0:
                        topic = _topic(data["title"])
                    elif not on_topic(data, topic):
                        log.info("fuori tema (%s), scartata: %s", topic, final)
                        continue  # né indicizzata né usata per trovare altri link
                if depth < max_depth:
                    for link in data["links"]:
                        n = normalize(link)
                        if n and n not in seen and wanted(n, root_host, include_prefix):
                            seen.add(n)
                            next_level.append(n)
                    if on_found:
                        on_found(min(len(seen), max_pages))
                if not data["text"]:
                    continue
                if is_listing(final, data["title"]):
                    log.info("pagina elenco, solo link: %s", final)
                    continue
                canon = normalize(data["canonical"]) if data["canonical"] else None
                h = hashlib.sha1(re.sub(r"\W+", "", data["text"].lower()).encode()).hexdigest()
                if normalize(final) in done_urls or (canon and canon in done_urls) or h in text_hashes:
                    log.info("duplicato, scartata: %s", final)
                    continue
                done_urls.update(x for x in (normalize(final), canon) if x)
                text_hashes.add(h)
                yield {**data, "url": final}
            level = next_level
