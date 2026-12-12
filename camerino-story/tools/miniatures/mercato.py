"""An animated row of festival shop windows for Camerino Kids."""
import argparse
from math import cos, sin, tau
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))

from model import reset
from shopfront import stall, canopy, BRASS, MILK, WOOD
from specialties import torrone, pasta
from studio import export, light, save


def libri(p, sign):
    palette = ('AF3122','F5C353','246F7C','4B457A','AE5934','2B4D6B','64A378')
    for j in range(3):
        base = .66+j*.55
        for i in range(15):
            x = (i-7)*.119
            colour = palette[(3*j+5*i)%7]
            if j==1 and i in range(5,10):
                # The books on the counter lie flat, showing their page edges.
                z = base+.047+.095*(i-5)
                p.box((0,-.606,z),(.479,.367,.084),MILK,0)
                for side in (-1,1):
                    p.box((0,-.606,z+.042*side),(.493,.385,.011),colour,0)
                p.box((-.239,-.606,z),(.021,.384,.093),colour,0)
            else:
                h = .411+.061*sin(i*1.94+j*3)
                p.box((x,-.59,base+h/2),(.113,.328,h),colour,.012,seg=1)
                for z in (.057,h-.067):
                    p.box((x,-.755,base+z),(.105,.014,.021),BRASS,0)
    for d in (-1,1):
        for side in (-1,1):
            sign.box((.074*d,side*.084,-.443),(.03,.166,.223),MILK,.014,(side*.19,0,0),seg=1)
            sign.box((.074*d,side*.084,-.567),(.042,.187,.028),BRASS,0,(side*.19,0,0))


def fiori(p, sign):
    flowers = ('FFDD4D','FA5D7B','FFF0C8','FF8C36','C290ED')
    for j in range(3):
        base = .66+j*.55
        for i in range(5):
            x = (i-2)*.355
            tint = flowers[(i+2*j)%5]
            p.turn((x,-.59,base),[(0,.079),(.146,.121),(.149,.135),
                   (.184,.135),(.194,.098)], WOOD if j%2 else 'BC5E37',n=10)
            p.cylinder((x,-.59,base+.14),.124,.016,MILK,0,n=10)
            p.stick((x,-.59,base+.167),(x,-.6,base+.365),.018,'294E34',n=5)
            for s in (-1,1):
                p.oval((x+s*.065,-.584,base+.239),(.106,.06,.044),'619B48',
                       (0,-s*.66,0),n=6)
            for k in range(6):
                a = tau*k/6
                p.oval((x+.073*cos(a),-.618,base+.37+.073*sin(a)),.055,tint,n=6)
            p.oval((x,-.668,base+.372),.059,'FFAC2A',n=7)
    for d in (-1,1):
        for i in range(7):
            a = tau*i/7
            sign.oval((d*.07,.117*cos(a),-.436+.117*sin(a)),.066,MILK,n=8)
        sign.oval((d*.082,0,-.436),.087,BRASS,n=8)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--glb', type=Path, default=HERE.parents[1]/'frontend/public/game/assets/stage')
    parser.add_argument('--studio', type=Path, default=HERE/'renders')
    parser.add_argument('--preview', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    scene = reset(6)
    for i, (maker, colour) in enumerate([(torrone,'BE3528'), (libri,'285888'),
                                         (pasta,'E78616'), (fiori,'28835C')]):
        shop = stall(maker.__name__.title(), colour, (i-1.5)*2.831)
        maker(shop,canopy(shop,colour,i*1.254))
    export(scene,'mercato',args.glb.resolve(),12)
    # Small warm sources under the awning keep the recessed shelves legible.
    for i in range(4):
        x = (i-1.5)*2.831
        light('Shop lamp', (x,-1.30,1.89),'FFE9C8',15,1.23,(x,-.38,1.62))
    save(scene,'mercato',args.studio.resolve(),args.preview,width=12.8,focus=1.44,azimuth=.132)


if __name__ == '__main__':
    main()
