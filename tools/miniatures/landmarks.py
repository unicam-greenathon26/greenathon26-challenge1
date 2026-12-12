"""Blender studies for three stops on the Camerino walk.

These are deliberately compressed theatrical models. Geometry, staging and
small details such as pots and books are original, with the city's inventory
and architectural photographs as visual references. See README for sources.
"""
import argparse
from math import cos, sin, tau, pi
from pathlib import Path
from random import Random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from model import Part, X, frames, reset
from actors import DARK, GOLD, IVORY, BROWN, RED, BLUE, owl
from scenery import stage, arch, flowers, shrub, volume, tree, PINE, WOOD, STONE, ROOF, TERRACOTTA
from studio import save, export

PALE = 'FFDFB1'
SAND = 'EDB680'
TRIM = 'FFF0D7'
GLASS = '324357'
BRICK = 'C97751'


def arc(x, z, radius, start=0, end=pi, n=18):
    return [(x+radius*cos(a), z+radius*sin(a))
            for a in (start+(end-start)*i/n for i in range(n+1))]


def rosette(p, x, y, z, size):
    p.cylinder((x,y,z), size, .057, TRIM, .014, X, n=20)
    p.cylinder((x,y-.025,z), size*.761, .027, STONE, .01, X, n=20)
    for i in range(6):
        a = i*tau/6
        p.oval((x+size*.39*cos(a), y-.045, z+size*.39*sin(a)),
               (size*.331, .021, size*.169), PALE, (0,-a,0), n=6)


def gallery(base, bays, at, yaw):
    """Through arches, including the actual reveals and the space behind."""
    g = Part('Loggia', base, at, (0,0,yaw))
    width = bays*1.04
    g.box((0,.586,1.58), (width+.18,.245,3.04), 'D48A59', .032)
    g.box((0,.233,2.503), (width+.18,.576,1.21), PALE, .015)
    g.box((0,.236,3.089), (width+.276,.857,.098), ROOF, .02)
    g.box((0,.213,3.022), (width+.246,.709,.068), WOOD, .012)
    for i in range(3*bays+1):
        g.box((-width/2+i*.3467,.217,3.147), (.077,.813,.051), TERRACOTTA, .015, seg=1)
    g.box((0,.224,.081), (width+.164,.855,.105), 'EDC598', .019)
    for z, h, tone, w in [(1.897,.065,TRIM,.342), (1.965,.11,SAND,.295), (2.058,.064,TRIM,.354)]:
        g.box((0,0,z), (width+.192,w,h), tone, .013, seg=1)
    for i in range(bays+1):
        x = i*1.04-width*.5
        g.box((x,0,.197), (.243,.243,.132), SAND, .027, seg=1)
        g.turn((x,0,.261), [(0,.128),(.038,.119),(.073,.086),(.097,.075),
               (.826,.065),(.849,.083),(.884,.086),(.963,.123)], TRIM, 14)
        g.box((x,0,1.246), (.244,.244,.082), TRIM, .015, seg=1)
        g.box((x,0,1.182), (.191,.191,.031), SAND, .008, seg=1)
        rosette(g,x,-.094,1.732,.124)
        # Iron braces between the column and the far wall.
        g.stick((x,0,1.31), (x,.525,1.31), .015, DARK, 6)
        if i == bays:
            continue
        x += .52
        opening = arc(x, 1.275, .445, pi, 0)
        g.cut([(x-.52,1.275), *opening, (x+.52,1.275), (x+.52,1.91), (x-.52,1.91)],0,.159,SAND)
        for j in range(9):
            a = pi*j/9
            edge = arc(x,1.275,.526,a,a+pi/9,3)
            g.cut([*edge, *arc(x,1.275,.429,a+pi/9,a,3)],-.066,.135,
                  'F8DDB0' if j%2 else TRIM)
        g.stick((x-.51,0,1.322),(x+.51,0,1.322),.011,DARK,6)
        # Recessed cross windows in the upper storey.
        g.box((x,-.06,2.521),(.58,.095,.771),SAND,.016,seg=1)
        g.box((x,-.109,2.52),(.457,.027,.668),GLASS,0)
        for side in (-1,1):
            g.box((x+side*.104,-.125,2.422),(.134,.02,.341),'69848B',0)
            g.box((x+side*.104,-.125,2.714),(.134,.02,.121),'91ABB1',0)
        g.box((x,-.119,2.51),(.047,.079,.709),TRIM,.008,seg=1)
        g.box((x,-.119,2.638),(.489,.079,.045),TRIM,.008,seg=1)
        g.box((x,-.111,2.152),(.636,.171,.067),TRIM,.012,seg=1)
        if i % 2:
            arch(g,x,.443,.123,.45,.887,WOOD,STONE)


def palazzo():
    """The courtyard arches, carved roundels and upper cross windows."""
    base = stage('PalazzoDucale', grass=False)
    gallery(base, 5, (0,1.335,0), 0)
    for side in (-1,1):
        gallery(base, 3, (side*2.6,-.225,0), -side*pi/2)
        # Cutaway edges and return walls close the rear corners of the loggia.
        base.box((side*2.93,1.678,1.56),(.735,.724,3), STONE, .044)
        base.box((side*2.91,1.647,3.073),(.852,.821,.136), ROOF, .042)
        base.box((side*3.036,-1.84,2.52),(.702,.127,1.063), SAND, .015)
        base.box((side*3.067,-1.872,1.021),(.273,.196,1.899), STONE, .028)
        for z, h in [(.211,.158),(1.322,.062),(1.91,.158),(2.984,.061)]:
            base.box((side*3.067,-1.876,z),(.331 if z < 1.8 else .768,.221,h),TRIM,.016)
        rosette(base,side*3.04,-1.91,2.471,.215)
        shrub(base,side*3.48,-.852,.644)
        shrub(base,side*3.51,.158,.775)
        shrub(base,side*3.538,.904,.586)
        flowers(base,side*3.523,-1.153,.793)
        shrub(base,side*2.824,-2.005,.517)
        flowers(base,side*2.81,-2.163,.606)
    rng = Random(468)
    for row in range(12):
        y = -2.356 + row*.306
        for i in range(-5,6):
            x = i*.452
            if (abs(x)+.226)**2/3.89**2 + (abs(y)+.153)**2/2.92**2 > 1:
                continue
            base.box((x,y,.066),(.446,.298,.047),rng.choice(['DD9067','CA7C54','F1AC73','D98658']),.009,seg=1)
    for side in (-1,1):
        base.box((2.29*side,-.355,.084),(.105,3.284,.041),TRIM,.008,seg=1)
        for y in (.63,-1.45):
            planter = Part('Citrus',base,(side*1.91,y,.088), scale=.54)
            planter.turn((0,0,0),[(0,.33),(.53,.453),(.54,.521),(.67,.52)],ROOF,16)
            tree(planter,0,0,1.99)
            for i in range(5):
                a = tau*i/5
                planter.oval((.59*cos(a),.58*sin(a),1.426+.174*sin(3*a)),.083,'FF851D',n=8)
        flowers(base,side*1.44,-1.577,.744)
    for y in (.938,-1.968):
        base.box((0,y,.083),(4.65,.084,.045),TRIM,.01,seg=1)
    volume(base,(0,-.8,.091),.17,BLUE,.77)
    volume(base,(0,-.795,.266),-.17,RED,.76)
    owl(base,(0,-.824,.447),.658)


BUILDERS = {'palazzo': palazzo}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('names', choices=list(BUILDERS), nargs='+')
    parser.add_argument('--preview', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    for name in args.names:
        scene = reset(8)
        BUILDERS[name]()
        export(scene, name, HERE.parents[1]/'frontend/public/game/assets/stage', 12)
        save(scene, name, HERE/'renders', preview=args.preview, width=9.6, focus=1.73, azimuth=.33)
