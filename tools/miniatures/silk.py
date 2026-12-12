"""Silk festival standards hung from brass rails in the tabletop finale."""
from math import cos, sin, tau

from mathutils import Euler

from actors import GOLD, LEATHER, SUN
from flex import Sheet
from model import frames
from scenery import teams

HALF = .529
LENGTH = 2.184
TIP = .315
FOLDS = 14


def panel(flag, edges, colour, height=.0, depth=.009):
    """Sew the two surfaces along a varying row of left and right edges."""
    start = len(flag.points)
    rows = len(edges)
    n = rows*2
    pts,faces = [],[]
    for sign in (-1,1):
        for left,right,v in edges:
            pts.extend([(left,-height+sign*depth,-v),(right,-height+sign*depth,-v)])
        for k in range(0,n-2,2):
            # Clockwise in (x, v) faces the camera in (x, -z).
            faces.append((k,k+2,k+3,k+1) if sign<0 else (k+n,k+1+n,k+3+n,k+2+n))
    rim = [0,1] + list(range(3,n,2)) + list(range(n-2,0,-2))
    for k,i in enumerate(rim):
        j = rim[k-1]
        faces.append((j+n,j,i,i+n))
    flag.add(pts,faces,colour)
    return start


def fabric(flag, main, other):
    # The hems are integral to the cloth. Match every corner across the
    # vertical stripes so the armature never opens gaps at the seams.
    xs = [-HALF,-.502,-.471,-.455,-.416,-.39,-.35,-.3,-.25,-.2,-.18,
          -.15,-.1,-.05,0]
    xs += [-x for x in xs[-2::-1]]
    for i,(l,r) in enumerate(zip(xs,xs[1:])):
        band = min(i,len(xs)-2-i)
        colour = GOLD if band in (0,3) else main if band in (1,2) or band>=10 else other
        rows = [(l,r,(LENGTH-TIP)*j/36) for j in range(37)]
        index = panel(flag,rows,colour)
        for point in flag.points[index:]:
            v = -point.z/(LENGTH-TIP)
            point.z -= TIP*(1-abs(point.x)/HALF)*max(0,(v-.68)/.32)
    # Piping on the angled hem and a row of individual short gold threads.
    for side in (-1,1):
        flag.line([(side*HALF*i/22,0,-LENGTH+TIP*i/22) for i in range(23)],.019,GOLD)
        for j in range(16):
            u = (j+.5)/16
            x = side*HALF*u
            z = -LENGTH+TIP*u
            flag.line([(x,0,z),(x+side*.006,0,z-.041),(x+side*.011,0,z-.064)],
                      [.011,.014,.009],SUN if j%3==0 else GOLD,n=6)


def ripple(flag, phase):
    for point in flag.points:
        x,depth = point.x,-point.z
        wave = sin(17*x+1.38*depth+phase)+.39*sin(30*x-2.46*depth)
        gathering = .007+.02*abs(x)+.013*max(0,depth-1.26)
        point.y += gathering*wave
    for f,t in frames(2):
        poses = []
        for j in range(FOLDS):
            s = (j+.5)/FOLDS
            a = 3*t-phase-4.9*s
            breeze = .236+.093*cos(t-1.53*s+phase)
            roll = -.147-breeze*sin(a)-.145*s*cos(4*t-7*s-phase)
            twist = s*(.164*sin(a+.45)+.105*cos(5*t-4*s+phase))
            poses.append(Euler((roll, .017*s*sin(2*t-phase), twist)).to_quaternion())
        flag.bend(f,poses)


def standards(stage):
    for k,(main,other) in enumerate(teams):
        x,y,z = (k-1)*1.51,1.21,3.994
        stage.cylinder((x+.631,y,2.117),.044,4.14,LEATHER,n=12)
        stage.oval((x+.631,y,4.217),.099,GOLD)
        stage.stick((x-.706,y,z),(x+.704,y,z),.046,GOLD,n=16)
        for i in range(-2,3):
            stage.stick((x+i*.225-.057,y,z),(x+i*.225+.057,y,z),.063,main,n=14)
        stage.oval((x-.702,y,z),.063,SUN,n=12)
        flag = Sheet('Standard',stage,(x,y,z-.018),(0,0,-LENGTH),FOLDS)
        fabric(flag,main,other)
        ripple(flag,k*.802)
