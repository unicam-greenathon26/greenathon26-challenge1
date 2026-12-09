"""Geo (OpenStreetMap): reverse/search con Nominatim, luoghi vicini con Overpass.
Arricchimento opzionale: su qualsiasi errore ritorna None / [] e non blocca mai la risposta."""
import asyncio
import json
import math
import time
from pathlib import Path

import httpx

from ..config import settings
from ..models import Nearby, Place

NOMINATIM = "https://nominatim.openstreetmap.org"
OVERPASS_URLS = ["https://overpass-api.de/api/interpreter",
                 "https://overpass.kumi.systems/api/interpreter"]
TIMEOUT = 8
OVERPASS_TIMEOUT = 5  # per ogni server; i mirror partono solo se il primo fallisce

_cache: dict = {}  # solo risultati riusciti
_nominatim_lock = asyncio.Lock()
_last_nominatim = 0.0


def _headers() -> dict:
    return {"User-Agent": settings.osm_user_agent}


async def _nominatim(path: str, params: dict):
    """GET su Nominatim, al massimo 1 richiesta al secondo (anche tra richieste concorrenti)."""
    global _last_nominatim
    async with _nominatim_lock:
        wait = 1.05 - (time.monotonic() - _last_nominatim)
        if wait > 0:
            await asyncio.sleep(wait)
        try:
            async with httpx.AsyncClient(timeout=TIMEOUT, headers=_headers()) as client:
                r = await client.get(f"{NOMINATIM}{path}", params=params)
                r.raise_for_status()
                return r.json()
        finally:
            _last_nominatim = time.monotonic()


def _place_from(d: dict) -> Place | None:
    try:
        display = d.get("display_name") or ""
        addr = d.get("address") or {}
        name = (d.get("name") or addr.get("tourism") or addr.get("historic") or addr.get("amenity")
                or addr.get("road") or display.split(",")[0]).strip()
        if not name:
            return None
        return Place(name=name, display_name=display or name, lat=float(d["lat"]), lon=float(d["lon"]))
    except Exception:
        return None


async def reverse(lat: float, lon: float) -> Place | None:
    key = ("rev", round(lat, 4), round(lon, 4))
    if key in _cache:
        return _cache[key]
    try:
        d = await _nominatim("/reverse", {"format": "jsonv2", "lat": lat, "lon": lon,
                                          "zoom": 18, "accept-language": "it"})
        place = _place_from(d) if isinstance(d, dict) and "error" not in d else None
        if place:
            # le coordinate restano quelle dell'utente, il nome viene dall'OSM
            place = place.model_copy(update={"lat": lat, "lon": lon})
            _cache[key] = place
        return place
    except Exception:
        return None


_FILLER = {"sono", "siamo", "mi", "trovo", "troviamo", "sto", "stiamo", "davanti", "di", "fronte", "vicino", "presso",
           "nei", "pressi", "a", "al", "alla", "allo", "all", "in", "nel", "nella", "il", "lo", "la", "l", "del", "della",
           "dei", "delle", "qui", "ora", "adesso", "vorrei", "visitare", "si", "chiama",
           # inglese: l'interfaccia è in inglese e i turisti scrivono "I'm in front of the Rocca"
           "i", "m", "am", "we", "re", "are", "at", "the", "of", "front", "near", "next", "to", "by", "outside",
           "inside", "standing", "here", "now", "what", "is", "who", "was", "were", "tell", "me", "about", "s"}


def _strip_filler(text: str) -> str:
    """'Sono davanti alla Rocca' -> 'Rocca': Nominatim non capisce le frasi, solo i nomi di luogo."""
    for ch in "'’,.?!":
        text = text.replace(ch, " ")
    words = text.split()
    while words and words[0].lower() in _FILLER:
        words.pop(0)
    return " ".join(words)


async def search(text: str) -> Place | None:
    text = text.strip()
    key = ("srch", text.lower())
    if key in _cache:
        return _cache[key]
    try:
        for q in dict.fromkeys([_strip_filler(text), text]):  # prima senza giri di parole (Nominatim non capisce le frasi), poi il testo intero
            if not q:
                continue
            d = await _nominatim("/search", {"format": "jsonv2", "q": f"{q} Camerino",
                                             "viewbox": settings.camerino_viewbox, "bounded": 1,
                                             "limit": 1, "accept-language": "it"})
            place = _place_from(d[0]) if isinstance(d, list) and d else None
            if place:
                _cache[key] = place
                return place
        return None
    except Exception:
        return None


def _dist_m(lat1, lon1, lat2, lon2) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (math.sin((p2 - p1) / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2)
    return 6371000 * 2 * math.asin(math.sqrt(a))


def _category(tags: dict) -> str:
    for key in ("historic", "tourism", "amenity", "leisure"):
        v = tags.get(key)
        if v:
            return key if v == "yes" else v
    return "poi"


# Istantanea OSM dei luoghi di Camerino (export Overpass una tantum): i server Overpass pubblici
# sono spesso saturi, e la città è piccola. Dentro il riquadro di Camerino usiamo solo questa.
_POIS = json.loads((Path(__file__).with_name("camerino_pois.json")).read_text())["pois"]


def _in_camerino(lat: float, lon: float) -> bool:
    lon_min, lat_max, lon_max, lat_min = map(float, settings.camerino_viewbox.split(","))
    return lat_min <= lat <= lat_max and lon_min <= lon <= lon_max


def _nearby_snapshot(lat: float, lon: float, radius_m: int) -> list[Nearby]:
    out = []
    for p in _POIS:
        d = _dist_m(lat, lon, p["lat"], p["lon"])
        if d <= radius_m:
            out.append(Nearby(name=p["name"], category=p["category"], distance_m=round(d), lat=p["lat"], lon=p["lon"]))
    out.sort(key=lambda n: n.distance_m)
    return out[:10]


async def nearby(lat: float, lon: float, radius_m: int = 500) -> list[Nearby]:
    if _in_camerino(lat, lon):
        return _nearby_snapshot(lat, lon, radius_m)
    key = ("near", round(lat, 4), round(lon, 4), radius_m)
    if key in _cache:
        return _cache[key]
    around = f"(around:{radius_m},{lat},{lon})"
    query = f"""[out:json][timeout:{TIMEOUT}];
(
  nwr{around}["tourism"]["tourism"!~"^(information|yes)$"]["name"];
  nwr{around}["historic"]["name"];
  nwr{around}["amenity"~"^(restaurant|cafe|bar|place_of_worship|library|theatre)$"]["name"];
  nwr{around}["leisure"="park"]["name"];
);
out center tags 100;"""
    try:
        elements = None
        async with httpx.AsyncClient(timeout=OVERPASS_TIMEOUT, headers=_headers()) as client:
            for url in OVERPASS_URLS:  # server pubblico spesso al limite: proviamo i mirror
                try:
                    r = await client.post(url, data={"data": query})
                    r.raise_for_status()
                    elements = r.json().get("elements", [])
                    break
                except Exception:
                    continue
        if elements is None:
            return []
        out, seen = [], set()
        for el in elements:
            tags = el.get("tags") or {}
            name = (tags.get("name") or "").strip()
            c = el.get("center") or el
            if not name or name.lower() in seen or "lat" not in c or "lon" not in c:
                continue
            seen.add(name.lower())
            out.append(Nearby(name=name, category=_category(tags),
                              distance_m=round(_dist_m(lat, lon, c["lat"], c["lon"])),
                              lat=c["lat"], lon=c["lon"]))
        out.sort(key=lambda n: n.distance_m)
        out = out[:10]
        _cache[key] = out
        return out
    except Exception:
        return []
