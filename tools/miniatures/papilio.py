"""An original swallowtail carved for the potted oranges in the palace."""
from math import atan2, cos, pi, sin, tau

from mathutils import Euler, Quaternion, Vector

from flex import Sheet
from model import frames, Part, paint

DARK = '222033'
BUTTER = 'FFE766'
CREAM = 'FFEFA0'
BLUE = '2989D3'
RIM = (
    (.029,-.126),(.226,-.27),(.493,-.383),(.742,-.418),(.972,-.409),
    (.948,-.287),(.881,-.166),(.806,-.045),(.716,.059),(.624,.171),
    (.615,.302),(.548,.41),(.422,.484),(.274,.551),(.147,.564),(.051,.487),(.017,.34),
)
INK = tuple(map(paint,(DARK,BUTTER,CREAM,BLUE,'69C6F3','CDA236','F98027')))


def membrane(wing,side):
    """Trace each vein from the thorax. Scallop the margins between veins
    and raise the lighter cells along a shallow camber on both surfaces.
    """
    indices = {}

    def point(ray,k,row,face,colour):
        if k==6:
            ray,k = ray+1,0
        key = ray,k,row,face,colour
        if key in indices:
            return indices[key]
        u = k/6
        bow = sin(tau*.5*u)**2
        a,b = RIM[ray], RIM[min(ray+1,16)]
        rim = (1-.044*bow) if ray>=9 else 1-.012*bow
        radius = (.046,.222,.34,.463,.52,.634,.706-.049*bow,
                  .792+.021*bow,.843,.884-.036*bow,.914+.018*bow,.947,rim)[row]
        x = radius*(a[0]*(1-u)+b[0]*u)
        y = radius*(a[1]*(1-u)+b[1]*u)
        # A convex leading edge gives way to a swept, corrugated hindwing.
        z = .088*x*(1-x)-.127*y*y+.017*radius*bow+.0037*face
        indices[key] = len(wing.points)
        wing.points.append(Vector((side*x,y,z)))
        wing.colors.append(INK[colour])
        return indices[key]

    for ray in range(16):
        for k in range(6):
            def cell(row):
                if ray in (0,15) or row==11 or k==0 or (ray<4 and k==5):
                    return 0
                if ray<=3:
                    return 2 if row in (4,5,6,9) and k in (2,3,4) else 0
                if row==9:
                    return 2 if 1<k<5 else 0
                if row in (6,7) and ray>=9 and 1<k<5:
                    return 4 if row==6 else 3
                if row>=6:
                    return 0
                if row==0 or (row==1 and ray<9) or (ray<=5 and row==3):
                    return 0
                return 1 if row>2 else 5
            for row in range(12):
                colour = cell(row)
                for face in (-1,1):
                    q = [point(ray,k+u,row+r,face,colour)
                         for u,r in ((0,0),(0,1),(1,1),(1,0))]
                    wing.faces.append(tuple(q[::face*side]))
            for row in (0,12):
                q = [point(ray,k+u,row,n,0) for u,n in ((0,-1),(1,-1),(1,1),(0,1))]
                wing.faces.append(tuple(q[::(1 if row==12 else -1)*side]))
    for ray in (0,16):
        for j in range(12):
            q = [point(ray,0,j+r,n,0) for r,n in ((0,-1),(1,-1),(1,1),(0,1))]
            wing.faces.append(tuple(q[::(1 if ray==0 else -1)*side]))


def ocelli(wing,side):
    # A red eyespot by the abdomen and a tapered tail on each hindwing.
    wing.line([(.397*side,.45,-.005),(.43*side,.5,-.009),(.491*side,.635,-.023),
               (.512*side,.689,-.012),(.512*side,.699,-.008)],
              [.026,.011,.014,.016,.005],DARK,9)
    for face in (-1,1):
        for x,y,z,r,colour in ((.167,.411,.014,.071,DARK),(.17,.423,.02,.055,'FF4827'),
                                (.181,.43,.024,.033,'FF8A2A'),(.173,.384,.029,.026,DARK)):
            wing.oval((x*side,y,-.002+face*z),(r,r*.92,.012),colour,n=12)


def anatomy(parent=None,at=(0,0,0),scale=1):
    body = Part('Macaone',parent,at,scale=scale)
    # Head toward -Y, abdomen tilted down behind the flight muscles.
    body.oval((0,.15,-.031),(.043,.195,.052),DARK,(-.229,0,0),n=14)
    body.oval((0,-.013,.014),(.056,.116,.061),DARK,n=16)
    body.oval((0,-.126,.018),(.057,.053,.054),DARK,n=14)
    wings = []
    for side in (-1,1):
        s = side
        body.oval((s*.038,.14,-.024),(.01,.148,.019),BUTTER,(-.204,0,0),n=9)
        body.oval((s*.043,-.022,.028),(.014,.092,.028),CREAM,n=9)
        body.oval((s*.041,-.137,.029),(.028,.033,.031),'162941',n=12)
        body.oval((s*.046,-.158,.048),.006,CREAM,n=8)
        stem = [(s*.018,-.153,.046),(s*.039,-.236,.091),
                (s*.092,-.304,.113),(s*.177,-.351,.121),(s*.217,-.366,.122)]
        body.line(stem,[.0034,.0037,.003,.004,.007],DARK,6)
        body.oval(stem[-1],(.008,.015,.008),'594430',(0,0,s*.939),n=7)
        wing = Sheet('Swallowtail',body,(s*.043,0,.033),(s*.982,0,0),6)
        membrane(wing,s)
        ocelli(wing,s)
        wings.append((s,wing))
    return body,wings


SOLE = -.145


def legs(body):
    pairs = []
    for k in (-1,0,1):
        limb = Part('Tarsi',body,(0,-.015+.052*k,-.021))
        fore = k*.064
        for s in (-1,1):
            limb.line([(s*.019,0,0),(s*.033,0,-.041),(s*.061,fore,-.028),
                       (s*.084,fore,-.103),(s*.091,fore*1.52,-.120)],
                      [.0065,.005,.006,.0035,.003],DARK,7)
            limb.oval((s*.091,fore*1.52,SOLE+.026),(.004,.006,.0054),DARK,n=7)
        pairs.append(limb)
    return pairs


def tuck(pairs,frame,lift):
    for limb,angle in zip(pairs,(-.367,.513,.486),strict=True):
        limb.key(frame,rot=(angle*lift,0,0))


def flutter(wings,frame,phase,strength,opening=.355):
    for side,wing in wings:
        # The outer vanes finish the stroke after the shoulder has reversed.
        # Twist about the long axis changes sign through the return stroke.
        def pose(station):
            t = phase-.337*station
            lift = opening + strength*(.91*cos(t)+.046*sin(2*t))+.059*station
            twist = -.11 + strength*.193*sin(t-.491)*station
            sweep = strength*.061*cos(t-.721)
            return (Quaternion((0,0,1),side*sweep) @ Quaternion((0,1,0),-side*lift)
                    @ Quaternion((1,0,0),twist))
        wing.bend(frame,[pose(i/5) for i in range(6)])


def proboscis(body):
    """The drinking tube unfurls after the six legs have settled."""
    length = .162
    tube = Sheet('Proboscis',body,(0,-.158,-.013),(0,0,-length),14)
    tube.turn((0,0,0),[(-length*(28-j)/28,.0028+.0016*j/28) for j in range(29)],
              '382536',6)
    return tube


def drink(tube,frame,openness):
    # The tangent turns almost a full circle in flight. Length stays constant.
    arc = 5.67-4.07*openness
    tube.bend(frame,[Quaternion((1,0,0),-.34+arc*i/13) for i in range(14)])


def ease(t):
    t = min(1,max(0,t))
    return t*t*(3-2*t)


def orbit(n):
    # Depart and return along the flower normal. Turn into the sideways
    # arc, then flare the wings and straighten the legs before touchdown.
    turn = min(1,max(0,(n-33)/117))
    u = .5-.5*cos(pi*turn)
    a = tau*u
    heading = atan2(.818*cos(a), .082*cos(2*a)-.411*sin(a))
    height = .85*sin(pi*u)+.316*sin(a)**2
    flit = ease(height/.46)
    flight = Euler((-.175*cos(a/2),-.183+.186*sin(a),heading)).to_quaternion()
    rest = Quaternion((0,0,1),pi+.116)
    location = Vector((.818*sin(a),.411*(1-cos(a))-.041*sin(2*a),height))
    return location,rest.slerp(flight,flit),flit


def visit(flower,level,scale=.288):
    body,wings = anatomy(flower,scale=scale)
    tube = proboscis(body)
    pairs = legs(body)
    body.obj.rotation_mode = 'QUATERNION'
    perch = level-scale*SOLE+.00065
    for f,t in frames(1):
        n = f-1
        at,q,flit = orbit(n)
        air = ease((n-24)/18)*ease((160-n)/19)
        stroke = 2*t+tau*18*min(1,max(0,(n-26)/131))
        phase = stroke+.32*sin(4*t)
        at.z += perch+.024*flit*sin(phase-.73)
        body.key(f,at=at)
        q.make_compatible(body.obj.rotation_quaternion)
        body.obj.rotation_quaternion = q
        body.obj.keyframe_insert(data_path='rotation_quaternion',frame=f)
        tuck(pairs,f,ease((n-36)/11)*ease((148-n)/12))
        flutter(wings,f,phase,.16+.203*air+.571*flit)
        drink(tube,f,1-ease((n-10)/17)*ease((181-n)/21))
    return body
