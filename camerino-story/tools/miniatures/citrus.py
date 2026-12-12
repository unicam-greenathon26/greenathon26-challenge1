"""An imagined group of potted oranges in the Palazzo Ducale courtyard."""
from math import atan2, cos, sin, sqrt, tau
from random import Random

from mathutils import Matrix, Vector

from model import frames, Part
from papilio import visit

COBALT = '24558E'
CREAM = 'FFF2D4'
HONEY = 'FFB433'


def pot(parent,x,y):
    # The painted frieze has its own glaze, separate from the soil and tree.
    vase = Part('Citrus',parent,(x,y,.09),scale=.54,finish='Enamel')
    vase.turn((0,0,0),[(0,.254),(.02,.295),(.067,.292),(.098,.25),(.143,.259),
                        (.218,.337),(.278,.367),(.363,.381),(.412,.378),
                        (.489,.347),(.51,.32),(.579,.314)],CREAM,32)
    for z,r,h,col in [(.044,.297,.032,COBALT),(.134,.274,.021,HONEY),
                      (.238,.365,.027,HONEY),(.43,.384,.029,HONEY),(.513,.334,.054,COBALT)]:
        vase.cylinder((0,0,z),r,h,col,.008,n=32)
    vase.turn((0,0,0),[(.241,.358),(.266,.369),(.34,.389),(.384,.392),
                        (.421,.383)],COBALT,32)
    for j in range(16):
        a = tau*j/16
        # The diamond follows the belly of the pot.
        def point(dx,z,r):
            b = a+dx*tau/32
            return r*sin(b),-r*cos(b),z
        vase.add([point(-.82,.338,.389),point(0,.271,.375),point(.82,.338,.389),
                  point(0,.402,.391),point(0,.341,.398)],
                 [(k,(k+1)%4,4) for k in range(4)],CREAM)
        vase.oval(point(0,.343,.397),(.021,.013,.028),HONEY,(0,0,a),n=6)
    vase.turn((0,0,0),[(.543,.322),(.568,.401),(.613,.41),(.637,.396),
                       (.641,.333),(.609,.309)],'E17C39',32)
    vase.cylinder((0,0,.596),.413,.022,HONEY,.006,n=32)
    for side in (-1,1):
        vase.line([(side*dx,0,z) for dx,z in [
            (.339,.222),(.416,.253),(.469,.31),(.49,.414),
            (.48,.501),(.43,.534),(.313,.53)]],.039,COBALT,9)
    return vase


def sprig(p,at,direction,colour):
    # A pointed leaf with a bent midrib.
    along = Vector(direction)
    scale = along.length
    orientation = along.to_track_quat('Z','Y').to_matrix()
    p.turn(at,[(h*scale,r*scale,w*scale,0,bend*scale) for h,r,w,bend in (
        (0,.018,.017,0),(.38,.206,.047,.058),(.63,.191,.051,.056),(.99,.004,.005,.002),
    )],colour,6,orientation)


def blossom(p,centre,normal,landing=False):
    face = normal.to_track_quat('Z','Y').to_matrix()
    for i in range(5):
        a = i*tau/5
        spot = centre + face @ Vector((.054*cos(a),.054*sin(a),.017))
        turn = face @ Matrix.Rotation(a,3,'Z') @ Matrix.Rotation(-.346,3,'Y')
        p.oval(spot,(.062,.043,.023),'FFFBE3',turn,n=7)
    if not landing:
        p.oval(centre+normal*.037,.041,'FFD049',n=8)
        return
    tilt = atan2(1,.34)
    flower = Part('Orange blossom',p,centre,(tilt,0,atan2(normal.x,-normal.y)))
    flower.cylinder((0,0,.051),.065,.04,'FFD049',.007,n=18)
    for i in range(14):
        a = i*tau/14
        flower.oval((.065*cos(a),.065*sin(a),.061),(.007,.007,.009),'FFA623',n=6)
    visit(flower,.071)


def edge(crowns,a,z):
    # Find the farthest intersection with the overlapping leaf masses.
    # An orange hangs just outside the leaves, with the stem embedded.
    radius = 0
    for (x,y,h),r in crowns:
        cross = x*cos(a)+y*sin(a)
        d = r*r-cross*cross-((z-h)/.89)**2
        if d>0:
            radius = max(radius,x*sin(a)-y*cos(a)+sqrt(d))
    return Vector((radius*sin(a),-radius*cos(a),z))


def plant(base,x,y,seed,visitor=False):
    vase = pot(base,x,y)
    earth = Part('Soil',vase)
    earth.cylinder((0,0,.607),.318,.032,'674332',.004,n=32)
    rng = Random(seed)
    orange = Part('Arancio',vase,(0,0,.608))
    orange.line([(0,0,-.013),(-.068,.011,.233),(-.063,.01,.467),
                 (.034,.04,.68),(0,0,1.41)],[.113,.079,.062,.049,.036],'7A4934',9)
    crowns = [((0,0,1.074),.598),((-.048,.014,1.421),.416)]
    phase = rng.random()*tau
    for j in range(8):
        a = phase+tau*j/8
        h = .95 + .214*(j%2) + rng.uniform(-.082,.088)
        c = (.441*sin(a),-.441*cos(a),h)
        crowns.append((c,rng.uniform(.339,.459)))
        orange.stick((-.06,0,.301+j*.043),c,.035,'985632',7)
    for i,(centre,r) in enumerate(crowns):
        colour = ('195C42','72A241','25704C','428543','4A954F','74A944')[i%6]
        orange.oval(centre,(r,r,r*.89),colour,n=12)
    leaves = ('326D37','478F40','87AF43','6C9F39','1B6344')
    for j in range(52):
        a = 2.4*j+phase
        z = rng.uniform(.72,1.74)
        tip = edge(crowns,a,z)
        radial = Vector((sin(a),-cos(a),0))
        out = Vector((cos(a),sin(a),rng.uniform(-1.34,1.17)))
        sprig(orange,tip-radial*.081,out*.225+radial*.197,rng.choice(leaves))
    for j in range(16):
        a = tau*j/16+phase
        radial = Vector((sin(a),-cos(a),0))
        z = .824+.309*(j%3)+rng.uniform(-.049,.081)
        spot = edge(crowns,a,z)
        fruit = spot+radial*.046
        r = rng.uniform(.099,.134)
        orange.oval(fruit,(r,r,r*1.04),rng.choice(('FF9E15','FF7816','FFAC0C')),n=10)
        stem = fruit+Vector((0,0,r))
        orange.stick(stem,stem-radial*.21+Vector((0,0,.069)),.012,'6B6A2D',6)
        sprig(orange,stem,(-.2*cos(a),-.2*sin(a),.056),'397D36')
    for j in range(6):
        a = -.216+phase*.14+j*tau/6
        spot = edge(crowns,a,1.252+.299*sin(j*2.628))
        normal = Vector((sin(a),-cos(a),.34)).normalized()
        landing = visitor and j==0
        centre = spot+normal*(.137 if landing else .032)
        if landing:
            orange.stick(spot-.068*normal,centre,.021,'28733F',7)
            sprig(orange,spot+normal*.042,(.212,.032,.134),'478F40')
        blossom(orange,centre,normal,landing)
    for f,t in frames(4):
        wind = .022*sin(t*3+phase)+.013*sin(t*5+phase*1.414)
        orange.key(f,rot=(.011*cos(t*2),wind,.02*sin(t*2+phase)))
    return orange
