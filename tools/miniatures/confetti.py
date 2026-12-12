"""Falling paper in the space between the stage edge and the silk."""
from math import cos, cosh, exp, log, pi, sin, tau
from random import Random

from actors import BLUE, GOLD, GREEN, IVORY, RED
from expressions import smooth
from model import frames, linear, Part

DURATION = 3
G = 9.81
SWATCHES = [RED,GOLD,GREEN,BLUE,IVORY]


def ribbon(stage, colour, length, curl):
    piece = Part('Paper ribbon', stage)
    # A shallow curve catches a flash of light at each turn.
    outline = []
    for i in range(-4,5):
        x = i/4
        outline.append((length*.5*x,curl*(x*x-.38)))
    piece.cut([*( (x,y-.006) for x,y in outline ),
               *( (x,y+.006) for x,y in reversed(outline) )],0,.078,colour)
    return piece


def fall(stage):
    rng = Random(737)
    phases = list(range(42))
    rng.shuffle(phases)
    for j,start in enumerate(phases):
        paper = ribbon(stage,SWATCHES[j%5],rng.uniform(.114,.205),rng.uniform(.003,.019))
        side = -1 if j%2 else 1
        row = j//2%4
        depth = (-2.153,-1.347,-.083,-1.522)[row] + rng.uniform(-.082,.082)
        width = (1.51,1.796,1.492,2.526)[row] + rng.uniform(-.139,.199)
        angular = rng.uniform(0,tau)
        yaw = rng.uniform(-1.3,1.3)
        terminal = rng.uniform(1.46,1.797)
        flutter = j%3 != 1
        amplitude = rng.uniform(.071,.155)
        rate = rng.uniform(1.12,2.01)
        drift = rng.uniform(-.182,.243)
        for f,t in frames(1):
            tick = (f-1+round(start*72/len(phases)))%72
            elapsed = tick/24
            phase = angular+rate*tau*elapsed
            # Analytic fall from rest with quadratic drag. Set the release
            # height from the available time, so slower strips begin lower.
            distance = lambda s: terminal**2/G*log(cosh(G*s/terminal))
            z = .23+distance(DURATION)-distance(elapsed)+.037*cos(2*phase)
            u = elapsed/DURATION
            x = width+drift*u+amplitude*sin(phase)+.122*sin(t*2+angular)
            if row == 0:
                x -= .99*smooth((u-.35)/.54)
            if row == 3:
                x += .376*sin(pi*u)
            y = depth+.114*cos(phase*.5)+.058*sin(phase)
            if flutter:
                roll = .93*sin(phase-.73)+.21*cos(phase*2)
            else:
                roll = 1.53*phase+.54*sin(2*phase)
            size = max(.0001,smooth((tick-1)/7)*smooth((70-tick)/9))
            paper.key(f,at=(x*side,y,z),rot=(roll,.59*cos(phase),yaw+.56*cos(.613*phase)),
                      scale=size)
        linear([paper])
