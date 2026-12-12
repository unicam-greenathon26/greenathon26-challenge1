"""Modular trim for the streets. A bay is 3.30 m and faces Blender -Y.

The browser aligns instances with the repeat of the existing wall textures.
Use a little relief to catch low sun without intruding into the walking lane.
"""
from math import cos, sin, pi
from model import Part
from scenery import arch

STONE = 'EFCFA9'
EDGE = 'FFEDCD'
SHADE = 'B38870'
IRON = '323644'
HONEY = 'F8B849'
GLASS = '53777F'
FRAME = '382B30'


def opening(p, entrance):
    """Cut-stone voussoirs surround the lintel and half-round fanlight."""
    r, spring = (.94, 2.01) if entrance else (.67, 2.13)
    stone = (.19 if entrance else .15)
    foot = .02 if entrance else .18
    crown = spring+r
    arch(p, 0, -.017, foot, (r+stone)*2, crown+stone-foot, SHADE)
    arch(p, 0, -.054, foot, 2*r, crown-foot, FRAME)
    for side in (-1, 1):
        x = side*(r+stone/2)
        p.box((x,-.109,(spring+foot)/2), (stone,.19,spring-foot), STONE, .013, seg=1)
        p.box((x,-.127,spring-.054), (stone+.074,.235,.107), EDGE, .01, seg=1)
        p.box((x,-.122,.208), (stone+.045,.245,.35), SHADE, .018, seg=1)
    for j in range(13):
        a,b = (j+.014)*pi/13, (j+.986)*pi/13
        outer = r+stone+(.048 if j==6 else 0)
        points = [(rr*cos(t), spring+rr*sin(t)) for rr,t in
                  ((r,a),(outer,a),(outer,b),(r,b))]
        p.cut(points, -.102, .26 if j==6 else .192, EDGE if j in (1,6,11) else STONE)
    p.box((0,-.092,spring), (2*r,.084,.093), '6A4535', .009, seg=1)
    for j in range(1,8):
        t = pi*j/8
        p.stick((0,-.096,spring),(r*cos(t),-.096,spring+r*sin(t)),.018, 'BF8B5C', n=5)
    p.box((0,-.152,.043), (2*r+.35,.36,.13), STONE, .017, seg=1)
    if entrance:
        for i in (-1,1):
            x = i*r/2
            p.box((x,-.09,1.034), (r-.029,.082,1.903), '7B442D', .014, seg=1)
            for h in (.48,1.246,1.781):
                size = .66 if h<1.6 else .235
                p.box((x,-.133,h), (.77,.026,size), '542F2B', .009, seg=1)
                p.box((x,-.155,h), (.674,.047,size-.098), '97553A', .018, seg=1)
            p.oval((i*.121,-.209,1.075),(.057,.054,.071),HONEY,n=7)
            p.oval((i*.121,-.161,1.073),(.076,.03,.107),'855028',n=6)
    else:
        p.box((0,-.087,1.134), (1.22,.058,1.825), GLASS, .012, seg=1)
        p.box((0,-.123,1.807), (1.18,.019,.488), '87A2A3', 0)
        for j in range(-2,3):
            p.box((j*.237,-.148,1.117),(.029,.032,1.821),IRON,0)
        for z in (.52,1.176,1.738):
            p.box((0,-.158,z),(1.307,.042,.044),IRON,0)
        p.box((0,-.127,.171),(1.43,.234,.227),STONE,.013,seg=1)


def workshops():
    opening(Part('Portone', at=(-20,8,0)), True)
    opening(Part('Bottega', at=(-16,8,0)), False)
