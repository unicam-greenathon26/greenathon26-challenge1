from typing import Literal

from pydantic import BaseModel, Field


class Place(BaseModel):
    name: str
    display_name: str
    lat: float
    lon: float


class Nearby(BaseModel):
    name: str
    category: str
    distance_m: float
    lat: float
    lon: float


Mode = Literal["adult", "kids"]


class Image(BaseModel):
    id: int  # images.id; 0 per immagini che non stanno in `images` (upload pin, Wikimedia Commons)
    url: str  # "/images/<filename>" oppure URL assoluto (Wikimedia Commons)
    alt: str
    source_page_url: str  # pagina da cui è presa ("" se non c'è, es. upload senza link)
    credit: str | None = None  # testo del credito; None -> il frontend mostra il dominio di source_page_url


class Source(BaseModel):
    id: int  # chunk id
    title: str
    url: str


class Card(BaseModel):
    position: Literal["left", "right_top", "right_bottom"]
    kind: Literal["storia", "da_vedere", "da_fare", "curiosita", "info"]
    title: str
    body: str
    source_ids: list[int] = []


class Section(BaseModel):
    id: str
    question: str | None = None
    image: Image | None = None
    cards: list[Card] = Field(min_length=1, max_length=3)
    suggested_questions: list[str] = Field(min_length=2, max_length=3)
    sources: list[Source] = []
    mission: str | None = None  # solo modalità kids: mini-missione / indovinello (max ~25 parole)
    images: list[Image] = []  # fino a 3 immagini per lo sfondo (la prima è `image`)
    answered: bool = True  # False = nessuna fonte verificata risponde: il frontend chiede un'altra domanda


class StoryStartRequest(BaseModel):
    question: str | None = None  # domanda libera: la prima sezione risponde a questa (lat/lon opzionali la contestualizzano)
    text: str | None = None  # descrizione del luogo (vecchio flusso "dove sei?")
    lat: float | None = None
    lon: float | None = None
    mode: Mode = "adult"


class StoryStartResponse(BaseModel):
    story_id: str
    mode: Mode = "adult"
    place: Place | None = None
    nearby: list[Nearby] = []
    section: Section


class AskRequest(BaseModel):
    question: str
    mode: Mode | None = None  # se presente cambia la modalità della storia da questa sezione in poi


class AskResponse(BaseModel):
    section: Section


class StoryFull(BaseModel):
    story_id: str
    mode: Mode = "adult"
    place: Place | None = None
    nearby: list[Nearby] = []
    sections: list[Section] = []
