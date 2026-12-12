"""An endless road travelling under the three stationary racers."""
from math import cos, floor, pi, sin, tau

from actors import GOLD, IVORY, LEATHER
from model import linear, Part, Y
from films import FPS, SHOT_FRAMES

LENGTH = 5.84
LAPS = 4
SUBFRAMES = 4
SPEED = LAPS*LENGTH*FPS/SHOT_FRAMES
ROAD = .227
ROWS = 27
PITCH = LENGTH/ROWS
RADIUS = .216
SPAN = (LENGTH - tau*RADIUS)/2
NEAR, FAR = -.653-SPAN/2, -.653+SPAN/2
DEPTH = .055
LEVEL = ROAD-DEPTH/2
AXLE = LEVEL-RADIUS


def samples():
    for i in range(SHOT_FRAMES*SUBFRAMES+1):
        yield 1+i/SUBFRAMES, tau*i/(SHOT_FRAMES*SUBFRAMES)


def route(turns):
    """Continuous angle across each seam. The upper course travels toward +Y."""
    d = (turns-floor(turns))*LENGTH
    angle = floor(turns)*tau
    if d < SPAN:
        return NEAR+d, LEVEL, -angle
    d -= SPAN
    if d < pi*RADIUS:
        a = d/RADIUS
        return FAR + RADIUS*sin(a), AXLE + RADIUS*cos(a), -angle-a
    d -= pi*RADIUS
    if d < SPAN:
        return FAR-d, AXLE-RADIUS, -angle-pi
    a = (d-SPAN)/RADIUS
    return NEAR - RADIUS*sin(a), AXLE - RADIUS*cos(a), -angle-pi-a


def treadmill(base):
    base.box((0,-.653,.093),(4.929,SPAN,.115),LEATHER,.039)
    for end in (NEAR,FAR):
        base.cylinder((0,end,AXLE),RADIUS-.051,4.989,LEATHER,.008,Y,40)
    for side in (-1,1):
        base.box((side*2.527,-.653,.142),(.147,2.699,.184),GOLD,.043)
        for end in (NEAR,FAR):
            base.cylinder((side*2.608,end,.132),.058,.031,LEATHER,.004,Y)
            base.cylinder((side*2.623,end,.132),.039,.023,GOLD,.004,Y)
    for j in range(ROWS):
        row = Part('Travelling stones',base)
        for k in range(8):
            row.box(((k-3.5)*.604,0,0),(.598,PITCH-.005,DEPTH),
                    ('FBC692','E9AD76','F9B981')[(j+k)%3],.012,seg=1)
        # Bevel the backs so adjacent slats clear each other around a roller.
        for point in row.points:
            point.y *= 1-.27*(.5-point.z/DEPTH)
        if j%3 != 0:
            for side in (-1,1):
                row.box((side*.816,0,DEPTH/2+.001),(.043,PITCH-.035,.005),IVORY,0)
        for f,t in samples():
            y,z,angle = route(t/tau*LAPS+j/ROWS)
            row.key(f,at=(0,y,z),rot=(angle,0,0))
        linear([row])
