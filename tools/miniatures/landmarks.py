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


def swift(base, offset):
    """Bank around the clock in an ellipse, with alternating glides and flaps."""
    bird = Part('Swift',base)
    bird.oval((0,0,0),(.062,.166,.064),DARK,n=10)
    bird.oval((0,-.096,-.026),(.058,.093,.051),IVORY,n=10)
    bird.oval((0,-.099,.028),.064,DARK,n=10)
    bird.oval((0,-.161,.016),(.031,.055,.021),GOLD,n=8)
    for side in (-1,1):
        bird.oval((side*.038,.151,.001),(.025,.112,.017),DARK,(0,0,-side*.27),n=8)
        wing = Part('Sickle wing',bird,(side*.039,-.041,.014))
        wing.turn((0,0,0),[(0,.047,.08),(.127,.045,.099,0,.029),
                  (.238,.027,.063,.017*side,.089),(.381,.007,.012,.083*side,.251)],
                  '304A67',10,(0,side*pi/2,0))
        for f,t in frames(2):
            a = t+offset
            sweep = .094+.067*sin(3*a)+.743*cos(17*a)*(.56+.44*cos(3*a))
            wing.key(f,rot=(0,-side*sweep,0))
    for f,t in frames(3):
        a = t+offset
        bird.key(f,at=(3.034*cos(a),3.004*sin(a),3.872+.611*sin(2*a+.41)+offset*.374),
                 rot=(.11*sin(2*a),.471+.21*cos(3*a),a+pi))


def clock(p, y, z):
    p.cylinder((0,y,z),.295,.06,WOOD,.014,X, n=40)
    p.cylinder((0,y-.037,z),.268,.038,IVORY,.012,X,n=40)
    for i in range(12):
        a = tau*i/12
        p.box((.222*sin(a),y-.066,z+.222*cos(a)),(.017,.014,.049 if i%3 else .074),
              DARK,.004,(0,a,0),seg=1)
    for a,l in [(-.958,.157),(1.044,.191)]:
        p.stick((0,y-.072,z),(l*sin(a),y-.072,z+l*cos(a)),.015,DARK,8)
    p.oval((0,y-.084,z),.033,GOLD,n=10)


def santamaria():
    """Two tiers of brickwork and pilasters, a clock and a sandstone portal."""
    base = stage('SantaMariaInVia')
    p = Part('Santuario',base,(0,-.011,.052))
    p.box((0,.922,1.941),(3.357,2.13,3.892),BRICK,.052)
    p.cut([(-1.765,3.844),(1.765,3.844),(0,4.363)],.92,2.234,ROOF)
    p.cut([(-1.778,3.84),(1.778,3.84),(0,4.389)],-.224,.116,PALE)
    p.cut([(-.909,3.886),(.909,3.886),(0,4.317)],-.281,.061,STONE)
    for side in (-1,1):
        p.stick((side*.91,-.322,3.886),(0,-.322,4.317),.048,PALE)
        for j in range(13):
            p.stick((0,-.178+j*.174,4.378),(side*1.737,-.178+j*.174,3.875),.032,TERRACOTTA,7)
    p.stick((0,-.172,4.374),(0,-.172,4.748),.026,WOOD)
    p.stick((-.104,-.172,4.637),(.104,-.172,4.637),.022,WOOD)
    rng = Random(1503)
    for i in range(220):
        x,z = rng.uniform(-1.59,1.59), .15+.088*rng.randrange(41)
        if abs(x) > .73 or z > 1.65:
            p.box((x,-.144,z),(rng.uniform(.09,.193),.014,.061),
                  rng.choice(['CA7959','D98459','C07149','E29565']),0)
    for z,h,d,c in [(.126,.265,.182,STONE),(.282,.054,.224,SAND),
                       (1.977,.173,.261,STONE),(2.083,.076,.368,PALE),
                       (2.169,.101,.243,SAND),(3.737,.124,.261,STONE),
                       (3.825,.087,.385,PALE)]:
        p.box((0,-.185,z),(3.278+d,d,h),c,.014,seg=1)
    for side in (-1,1):
        for x in (side*.762,side*1.499):
            for bottom,top in [(.295,1.876),(2.219,3.672)]:
                p.box((x,-.205,(bottom+top)/2),(.196,.138,top-bottom),STONE,.009,seg=1)
                for z,w,h in [(bottom+.05,.252,.102),(bottom+.128,.215,.041),
                              (top-.071,.262,.074),(top-.015,.298,.05)]:
                    p.box((x,-.218,z),(w,.202,h),SAND,.01,seg=1)
        p.box((side*.447,-.261,.754),(.124,.163,1.253),PALE,.017,seg=1)
        p.box((side*.447,-.281,1.412),(.179,.212,.074),TRIM,.012,seg=1)
        p.box((side*.447,-.281,.224),(.179,.212,.134),STONE,.012,seg=1)
        p.box((side*.178,-.251,.733),(.349,.106,1.103),WOOD,.019)
        for z in (.483,.983):
            p.box((side*.198,-.305,z),(.249,.037,.396),BROWN,.014)
        p.oval((side*.058,-.32,.734),.027,GOLD,n=10)
        for z in (.859,1.466,2.79,3.246):
            p.box((side*1.132,-.152,z),(.41,.028,.359),'D5845E',.016,seg=1)
    p.box((0,-.259,1.481),(1.13,.221,.112),PALE,.016)
    p.line([(x,-.28,z) for x,z in arc(0,1.001,.741,.711,pi-.711)],.055,PALE)
    rosette(p,0,-.231,1.611,.109)
    for step in range(3):
        p.box((0,-.555+.146*step,.045+.061*step),(1.59-.121*step,.278,.112),TRIM,.013,seg=1)
    p.box((0,-.197,2.546),(.436,.131,.606),PALE,.028)
    p.box((0,-.277,2.527),(.29,.067,.441),GLASS,.012)
    p.box((0,-.313,2.527),(.038,.02,.426),SAND,.006)
    p.box((0,-.313,2.55),(.326,.02,.031),SAND,.006)
    clock(p,-.216,3.323)
    # The small domed belfry sits to the left behind the facade.
    x,y = -1.982,.94
    p.cylinder((x,y,1.4),.396,2.81,BRICK,.035,n=24)
    p.cylinder((x,y,2.804),.427,.114,PALE,n=24)
    for j in range(6):
        a = tau*j/6
        p.cylinder((x+.313*cos(a),y+.313*sin(a),3.223),.066,.851,STONE,n=10)
    p.turn((x,y,3.066),[(0,.211),(.061,.21),(.166,.153),(.264,.109),(.417,.071)],WOOD,16)
    p.cylinder((x,y,3.651),.444,.138,PALE,n=24)
    p.oval((x,y,3.724),(.389,.389,.39),'667885',n=20)
    p.cylinder((x,y,4.172),.039,.213,WOOD)
    for sign in (-1,1):
        tree(base,sign*2.813,.315,1.698+sign*.243)
        shrub(base,sign*2.58,-.54,.875)
        shrub(base,sign*3.052,-.65,.623)
        flowers(base,sign*2.513,-1.052)
        flowers(base,sign*1.22,-.627,.67)
    for phase in (0,1.15):
        swift(base,phase)
    volume(base,(1.365,-1.585,.082),-.122,RED,.562)
    owl(base,(1.364,-1.591,.22),.629,fly=False)


BUILDERS = {'santamaria': santamaria, 'palazzo': palazzo}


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
