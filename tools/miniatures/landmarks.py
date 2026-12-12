"""Blender studies for four stops on the Camerino walk.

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
from duomo import cathedral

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


def gallery(base, bays, at, yaw, open_back=False):
    """Through arches, including the actual reveals and the space behind."""
    g = Part('Loggia', base, at, (0,0,yaw))
    width = bays*1.04
    if open_back:
        # Keep the central bay open as a passage. The transverse braces
        # on either side terminate in masonry, just as on the closed wings.
        span = width/2-.394
        for sign in (-1,1):
            g.box((sign*(.469+span/2),.586,1.58),(span,.245,3.04),'D48A59',.022)
            g.box((sign*.478,.452,.717),(.12,.173,1.203),TRIM,.013)
        edge = arc(0,1.275,.423,pi,0)
        g.cut([(-.516,1.275),*edge,(.516,1.275),(.516,3.1),(-.516,3.1)],.59,.231,'D48A59')
        g.line([(x,.45,z) for x,z in edge],.06,TRIM)
    else:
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
        if i % 2 and (not open_back or abs(x) > .5):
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


def sanctuary(p):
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


def santamaria():
    """Two tiers of brickwork and pilasters, a clock and a sandstone portal."""
    base = stage('SantaMariaInVia')
    p = Part('Santuario',base,(0,-.011,.052))
    sanctuary(p)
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


def fontana(base):
    """The fluted garden fountain, with a cascade and concentric ripples."""
    basin = Part('Fontana',base,(-.071,-1.23,.076))
    bronze = '82553A'
    water = '329BA7'
    basin.cylinder((0,0,.057),1.01,.108,'D89B72',.029,n=48)
    basin.cylinder((0,0,.123),.942,.119,PALE,.033,n=48)
    basin.cylinder((0,0,.177),.843,.037,water,.016,n=48)
    basin.box((0,0,.206),(.42,.42,.092),bronze,.031)
    basin.turn((0,0,0),[(.211,.154),(.272,.155),(.294,.11),(.34,.093),
              (.381,.123),(.52,.077),(.665,.06),(.722,.135),(.772,.21),
              (.803,.363),(.862,.419),(.936,.421),(.95,.455)],bronze,36)
    for i in range(12):
        a = i*tau/12
        basin.line([(r*cos(a),r*sin(a),h) for r,h in [(.071,.33),(.119,.38),(.073,.496),(.057,.664)]],
                   [.021,.026,.019,.012],WOOD,6)
    for r,z in [(.164,.278),(.087,.635),(.42,.897),(.452,.958)]:
        basin.cylinder((0,0,z),r,.022,'BE8E54',.009,n=36)
    basin.cylinder((0,0,.962),.423,.023,water,.012,n=40)
    jet = Part('Jet',basin,(0,0,.965))
    jet.turn((0,0,0),[(0,.077),(.077,.044),(.183,.034),(.248,.054),(.32,.021)],'88DEDF',12)
    for f,t in frames(2):
        jet.key(f,scale=(1,1,.97+.082*sin(9*t)+.113*cos(15*t)))
    for i in range(9):
        a = i*tau/9
        basin.line([(r*cos(a),r*sin(a),.966-.763*u*u) for r,u in
                    [(.402+.246*j/10,j/10) for j in range(11)]],.018,'59C9CE',6)
        for radius in (.056,.096):
            basin.line([(.648*cos(a)+radius*cos(j*tau/12),.648*sin(a)+radius*sin(j*tau/12),.2)
                        for j in range(13)],.007,'8BE6DC',5)
    for i in range(3):
        drops = Part('Cascade',basin)
        for j in range(9):
            a = j*tau/9
            drops.oval((cos(a),sin(a),0),(.049,.05,.058),'CBFAE9',n=8)
        # Uniform radial speed, vertical displacement proportional to time².
        # Sink a drop into the pool before wrapping it back into the bowl.
        for f,t in frames(1):
            u = ((f-1+4*i)%12)/11
            radius = .404+.244*u
            size = (radius,radius,.617) if 0 < u < 1 else .0001
            drops.key(f,at=(0,0,.964-.78*u*u),scale=size)


def keep(wall):
    ashlar = 'CF8959'
    mortar = 'A76343'
    wall.box((0,0,.985),(4.92,1.31,1.97),ashlar,.065)
    wall.box((0,0,1.961),(4.987,1.408,.128),PALE,.034)
    wall.box((0,0,2.045),(4.87,1.307,.09),'82AB54',.03)
    for side in (-1,1):
        x = side*2.412
        wall.turn((x,0,0),[(0,.853),(.071,.852),(.859,.726),(.922,.726),
                  (2.189,.726),(2.246,.761),(2.323,.79)],ashlar,40)
        for z,r,h,c in [(.112,.862,.135,mortar),(.862,.764,.106,SAND),
                        (2.186,.756,.072,mortar),(2.312,.807,.099,PALE),
                        (2.377,.748,.064,'8BB251')]:
            wall.cylinder((x,0,z),r,h,c,.018,n=40)
        for j in range(28):
            a = tau*j/28
            wall.box((x+.725*cos(a),.725*sin(a),2.073),(.069,.067,.129),STONE,
                     .012,(0,0,a),seg=1)
    wall.box((.0,.632,1.695),(1.74,1.676,3.396),STONE,.047)
    wall.box((.0,.632,3.18),(1.851,1.741,.136),mortar,.033)
    wall.box((.0,.632,3.341),(1.876,1.768,.101),PALE,.036)
    for side in (-1,1):
        arch(wall,side*.37,-.216,2.38,.268,.46,DARK,PALE)
    arch(wall,0,-.661,.012,.981,1.358,'533528',PALE)
    arch(wall,0,-.695,.013,.748,1.202,'21383C')
    rng = Random(1977)
    for i in range(1,16):
        for j in range(-7,7):
            x = (j+.5*(i%2))*.232
            z = i*.115
            if (abs(x) > .697 or z > 1.528) and rng.random() < .48:
                wall.box((x,-.655,z),(rng.uniform(.127,.219),.021,.067),
                         rng.choice(['D89664','B77756','D09266','F3BD80']),.009,seg=1)


def rocca():
    """Lookout garden with a pared-back wall, round towers and square keep."""
    base = stage('RoccaBorgesca')
    wall = Part('Stonework',base,(0,.77,.053))
    keep(wall)
    for side in (-1,1):
        tree(base,side*1.921,1.937,3.314-.326*side)
        tree(base,side*3.23,-.594,1.624-.113*side)
        shrub(base,side*1.398,-.335,.826)
        shrub(base,side*2.524,-.778,.716)
        shrub(base,side*2.89,-1.181,.571)
        flowers(base,side*2.464,-1.197,.924)
        flowers(base,side*1.588,-1.982,.685)
    fontana(base)
    volume(base,(1.564,-1.226,.089),.132,BLUE,.531)
    owl(base,(1.567,-1.231,.213),.557,fly=False)


BUILDERS = {'duomo': cathedral, 'rocca': rocca, 'santamaria': santamaria, 'palazzo': palazzo}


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
