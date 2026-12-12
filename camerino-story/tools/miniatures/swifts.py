"""An original common swift. The shoulder, wrist and tail animate separately.

Dimensions are in metres, Blender -Y is forward. Reuse the same performance
for a small WebGL bird and for the Cycles skyline sequence.
"""
from argparse import ArgumentParser
from math import cos, sin, pi, tau
from pathlib import Path
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))

from model import frames, Part, reset
from studio import export, save

BACK = '33323A'
CHEST = '534643'
SOOT = '242433'
X = (-pi/2,0,0)


def primaries(body,side):
    """The leading edge is slightly bowed. Sweep the primaries back and
    taper their trailing edge, with a second hinge at the carpal joint.
    """
    s = side
    shoulder = Part('Arm wing',body,(s*.014,-.018,.006))
    rot = (0,s*pi/2,0)
    shoulder.turn((0,0,0),[
        (-.005,.006,.021,0,.009),
        (.024,.007,.029,-s*.002,.007),
        (.055,.006,.031,-s*.003,-.002),
        (.082,.004,.03,-s*.001,-.002),
        (.092,.003,.026,0,0),
    ],'3B3843',12,rot)
    hand = Part('Hand wing',shoulder,(s*.082,-.001,.001))
    hand.turn((0,0,0),[
        (-.009,.003,.025,0,-.001),
        (.005,.0046,.029,0,0),
        (.039,.0038,.026,s*.002,.008),
        (.072,.0027,.019,s*.003,.023),
        (.099,.0017,.011,s*.002,.046),
        (.121,.0005,.001,s*.005,.078),
    ],BACK,12,rot)
    # Reveal thin overlapping vanes along the inside of the sickle.
    for j in range(5):
        d = j*.015
        y = .024+.0019*j+.00064*j*j
        hand.oval((s*(d+.016),y,-.0018),(.002,.006,.014),
                  ('423D48','373643')[j%2],(0,s*pi/2,s*(.19+.106*j)),n=8)
    return shoulder, hand


def anatomy(parent=None, name='Apus', scale=1):
    body = Part(name,parent,scale=scale)
    body.turn((0,0,0),[
        (-.054,.003,.005),(-.036,.016,.018),(-.011,.0205,.0205),
        (.017,.017,.017),(.042,.012,.011,0,-.002),(.064,.005,.004,0,-.005),
    ],CHEST,18,X)
    body.oval((0,-.001,.008),(.021,.055,.014),BACK,n=18)
    body.oval((0,-.043,.005),(.017,.019,.016),BACK,n=18)
    body.oval((0,-.048,-.0045),(.0115,.014,.0067),'91897E',n=14)
    body.turn((0,0,.004),[(-.072,.0006,.00055),(-.064,.005,.002),
              (-.056,.009,.0035)],'2D2431',10,X)
    rig = []
    for side in (-1,1):
        body.oval((side*.013,-.052,.008),.00367,'120F19',n=10)
        body.oval((side*.0145,-.0545,.0095),.00079,'F7F1DC',n=8)
        tail = Part('Forked tail',body,(side*.004,.038,.002))
        tail.turn((0,0,0),[(0,.009,.003),(.031,.012,.003),(.042,.013,.002),
                  (.053,.009,.0013,side*.012),(.065,.0004,.0007,side*.018)],
                  SOOT,10,X)
        rig.append((side,*primaries(body,side),tail))
    return body, rig


def animate(body, rig, phase=0, path=None):
    """Three short flurries in a long glide. Slow the strokes to a readable
    3.5 cycles per second for a 24 fps film. The wrists lag the shoulders and
    fold on the rising stroke. Fan the fork when swinging into each turn.
    """
    for f,t in frames(1):
        t += phase
        turn = .41*sin(t+.9) + .17*sin(2*t-.44)
        stroke = 28*t + .35*sin(3*t)
        effort = max(0, min(1, (cos(3*t-2) - .38)*2.65))
        effort = effort*effort*(3-2*effort)
        beat = effort*sin(stroke)
        fold = effort*max(0,cos(stroke))
        if path:
            at,rot = path(t,beat,turn)
        else:
            at = (0,0,-.0031*beat)
            rot = (.07*sin(3*t-.21)-.037*beat,turn,.14*sin(2*t+1))
        body.key(f,at=at,rot=rot)
        for s,shoulder,hand,tail in rig:
            lift = .055 + .64*beat + .06*sin(t*4+s)
            sweep = .036 + .094*fold + .05*cos(3*t+.57)
            shoulder.key(f, rot=(-.16*effort*cos(stroke),-s*lift,s*sweep))
            hinge = -.08 + .244*effort*sin(stroke-1.08)
            hand.key(f, rot=(-.13*effort*cos(stroke-.63),-s*hinge,s*.19*fold))
            spread = .047 + .35*turn*turn + .033*effort
            tail.key(f, rot=(-.13*cos(t*3)-.04*beat,turn*.11,-s*spread))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--glb', type=Path, default=HERE.parents[1]/'frontend/public/game/assets/stage')
    parser.add_argument('--studio', type=Path, default=HERE/'renders')
    parser.add_argument('--preview', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    scene = reset(8)
    animate(*anatomy())
    export(scene,'swift',args.glb,0)
    save(scene,'swift',args.studio,args.preview,width=.445,focus=0,azimuth=.89,elevation=1.7,macro=True)


if __name__ == '__main__':
    main()
