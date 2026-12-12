"""Shared timing and chapter order for Blender, the native edits and FFmpeg."""
from dataclasses import dataclass
from math import tau

FPS = 24
SHOT_FRAMES = FPS*6

# Zero-based start/stop pairs for turning each leaf over and bringing it back.
LEAVES = ((2,30,106,133),(34,61,83,110))


@dataclass(frozen=True)
class Toll:
    at: float  # seconds from the first rooftop frame
    side: int
    note: int
    level: float
    pan: float


BELLS = (
    Toll(.481, -1, 62, .031, -.47),
    Toll(1.594, 1, 67, .023, .47),
    Toll(3.026, -1, 62, .030, -.369),
)


# Eleven cycles per runner through the Santa Maria shot. The soundtrack
# and the leg solver both use the same stagger in fractions of a cycle.
STRIDES = 11


def stagger(lane):
    return (.738+1.92*lane)/tau


def strikes(lane):
    duration = SHOT_FRAMES/FPS
    for beat in range(2*STRIDES):
        yield (beat/2-stagger(lane))*duration/STRIDES % duration


@dataclass(frozen=True)
class Film:
    title: str
    footage: str
    web: str
    projects: str
    score: str
    shots: tuple
    titles: tuple

    @property
    def frames(self):
        return SHOT_FRAMES*len(self.shots)


PALIO = Film(
    'Pip and the Palio', 'film', 'camerino-kids', 'Shots', 'score.wav',
    ('camerino','vigilia','corteo','corsa','spada','archivio'),
    ('Meet Pip','The bonfire','The procession','The footrace','The podium','The archive'),
)
FLIGHT = Film(
    'Pip over Camerino', 'flight', 'flight', 'Flight', 'flight.wav',
    ('departure','courtyard','rooftops','race','landing'),
    ('San Venanzio','Palazzo Ducale','Duomo','Santa Maria in Via','Rocca Borgesca'),
)
FILMS = {'palio': PALIO, 'flight': FLIGHT}
