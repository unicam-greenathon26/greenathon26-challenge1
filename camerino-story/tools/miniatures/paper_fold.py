"""Planar hinges for Pip's pop-up book. A and B are measured from the gutter."""
from dataclasses import dataclass
from math import acos, atan2, cos, hypot, pi, sin


def ease(value):
    t = min(1, max(0, value))
    return t*t*(3-2*t)


def opening(frame):
    """The back cover sweeps away from the visitor and settles on the desk."""
    tilt = pi*(1-ease((frame-24)/66))
    if 90 < frame < 100:
        tilt = .021*sin(pi*(frame-90)/10)**2
    return tilt


@dataclass(frozen=True)
class Fold:
    """A card on the near page, joined to the far page by a paper strip.

    The hinge is at (-a,0) in the YZ plane. The strip joins a point c up
    the card to a point b along the far page. Allow t for folded thickness.
    Choose b so that a flat card at 180 degrees and an upright one at
    zero degrees have exactly the same distance between attachment points.
    """
    a: float
    c: float
    t: float = .011

    @property
    def b(self):
        a,c,t = self.a,self.c,self.t
        return (a*c + t*(a-c-t))/(2*a+c-t)

    @property
    def length(self):
        return self.a+self.c-self.b

    def pose(self, angle):
        """Return card lean from vertical, strip start and strip pitch."""
        a,b,c,t = self.a,self.b,self.c,self.t
        y = b*cos(angle) + t*sin(angle)
        z = b*sin(angle) - t*cos(angle)
        r,h = hypot(y+a,z), hypot(c,t)
        cosine = (r*r+h*h-self.length**2)/(2*r*h)
        if abs(cosine) > 1+1e-8:
            raise ValueError('Fold cannot reach the opposite page')
        lean = atan2(z,y+a)+acos(max(-1,min(1,cosine)))-atan2(c,t)
        start = (-a+t*cos(lean)-c*sin(lean), c*cos(lean)+t*sin(lean))
        return lean,start,atan2(z-start[1],y-start[0])
