"""Shared timing and chapter order for Blender, the native edits and FFmpeg."""
from dataclasses import dataclass

FPS = 24
SHOT_FRAMES = FPS*6

# Zero-based start/stop pairs for turning each leaf over and bringing it back.
LEAVES = ((2,30,106,133),(34,61,83,110))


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
