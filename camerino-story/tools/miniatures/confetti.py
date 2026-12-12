"""Falling paper in the space between the stage edge and the silk."""
from math import cos, cosh, exp, log, pi, sin, tau
from random import Random

from actors import BLUE, GOLD, GREEN, IVORY, RED
from expressions import smooth
from films import FPS, SHOT_FRAMES
from model import frames, linear, Part

DURATION = 3
G = 9.81
SWATCHES = [RED,GOLD,GREEN,BLUE,IVORY]


def ribbon(stage, colour, length, curl, name='Paper ribbon'):
    piece = Part(name, stage)
    # A shallow curve catches a flash of light at each turn.
    outline = []
    for i in range(-4,5):
        x = i/4
        outline.append((length*.5*x,curl*(x*x-.38)))
    border = [(x,y-.006) for x,y in outline]
    border.extend((x,y+.006) for x,y in reversed(outline))
    piece.cut(border,0,.078,colour)
    return piece


def fall(stage):
    rng = Random(737)
    # Stagger the releases within each stream so a faster piece has
    # room to settle before the following one catches up.
    for j in range(42):
        paper = ribbon(stage,SWATCHES[j%5],rng.uniform(.114,.205),rng.uniform(.003,.019))
        side = -1 if j%2 else 1
        row = j//2%4
        depth = (-2.153,-1.385,-.286,-1.657)[row] + rng.uniform(-.062,.062)
        width = (1.51,1.796,1.51,2.526)[row] + rng.uniform(-.139,.199)
        angular = rng.uniform(0,tau)
        yaw = rng.uniform(-1.3,1.3)
        terminal = (1.576,1.704,1.572,1.532)[row]+rng.uniform(-.068,.068)
        flutter = j%3 != 1
        amplitude = rng.uniform(.071,.155)
        rate = rng.uniform(1.12,2.01)
        drift = rng.uniform(-.182,.243)
        start = 12*(j//8) + (5*j)%8 + rng.randint(-1,1)
        def distance(s):
            return terminal**2/G*log(cosh(G*s/terminal))
        for f,t in frames(1):
            tick = (f-1+start)%72
            elapsed = tick/24
            phase = angular+rate*tau*elapsed
            # Analytic fall from rest with quadratic drag. Set the release
            # height from the available time, so slower strips begin lower.
            base = (.241,.241,.614,.543)[row]
            z = base+distance(DURATION)-distance(elapsed)+.037*cos(2*phase)
            u = elapsed/DURATION
            x = width+drift*u+amplitude*sin(phase)+.122*sin(t*2+angular)
            if row == 0:
                x -= .99*smooth((u-.35)/.54)
            if row == 2:
                x = 1.51+.442*(x-1.51)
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


def burst(line,count=156):
    """Two staggered fans just behind the finish. Accept a take only if
    every strip can fly freely from release to the cut, including subframes.
    """
    import numpy as np
    rng = Random(496)
    first = 94
    ticks = np.arange(first,SHOT_FRAMES+3)
    # The rotating corners sit within 44 mm of the long axis of each strip.
    # Inactive intervals live well outside the shot.
    paths = np.full((count,len(ticks),3),1e3)
    radii = np.empty((count,1))
    for i in range(count):
        side = 1 if i%2 else -1
        length = rng.uniform(.114,.218)
        radii[i,0] = ((length*.5)**2+.044**2)**.5
        for _ in range(500):
            start = rng.randint(first,117)
            x = rng.uniform(3.21,3.713)
            y = line+rng.uniform(max(1.63,3.28-.114*(start-first)),4.36)
            z = rng.uniform(1.954,2.456)
            vx = rng.uniform(2.86,8.17)
            vy = rng.uniform(-1.252,3.537)
            lift = rng.uniform(5.117,11.114)
            fall = rng.uniform(1.94,3.74)
            phase = rng.random()*tau
            freq = rng.uniform(1.33,2.25)*tau
            amplitude = rng.uniform(.066,.196)
            t = (ticks[start-first:]-start)/FPS
            # Linear air resistance. A lateral flutter grows as the initial
            # horizontal speed decays. Keep the final fall airborne at the cut.
            drag = G/fall
            run = (1-np.exp(-drag*t))/drag
            h = z+(lift+fall)*run-fall*t
            if h[-1]<.201:
                continue
            wave = phase+t*freq
            path = np.column_stack((
                side*(x-vx*(1-np.exp(-2.141*t))/2.141+amplitude*np.sin(wave)*drag*run),
                y+vy*run+side*.079*np.cos(wave*.591),h))
            # The piece centres use linear keys. Find the minimum separation
            # along each pair of segments in their relative frame of motion.
            d = paths[:i,start-first:]-path
            delta = np.diff(d,axis=1)
            p = d[:,:-1]
            u = -(p*delta).sum(2)/np.maximum((delta**2).sum(2),1e-12)
            closest = p+np.clip(u,0,1)[:,:,None]*delta
            if ((closest**2).sum(2)<(radii[i]+radii[:i]+.004)**2).any():
                continue
            paths[i,start-first:] = path
            break
        else:
            raise ValueError(f'No clear arc for piece {i}')

        paper = ribbon(None,rng.choice((*SWATCHES,GOLD)),length,
                       rng.uniform(.006,.021),'Coriandoli')
        spin = rng.choice((-1,1))
        paper.key(1,scale=0)
        for k,(pt,angle) in enumerate(zip(path,wave)):
            roll = spin*(1.12*angle+.57*sin(2*angle)) if i%3 else .97*sin(angle)
            paper.key(start+k,at=pt,rot=(roll,.767*cos(angle),phase+.64*angle),
                      scale=smooth(k/2))
        linear([paper])
