"""Twin cathedral bells on bronze pivots for the tabletop, walk and aerial view."""
from math import cos, exp, sin, tau

from actors import BROWN, GOLD
from films import BELLS, FPS
from model import Part, X, frames, linear


def casting(tower):
    pivot = 1.936
    # The axle bridges two blocks fixed below the crowns of the arches.
    for sign in (-1,1):
        tower.box((0,sign*.354,pivot+.034),(.123,.133,.168),BROWN,.014)
        tower.cylinder((0,sign*.423,pivot),.043,.031,GOLD,.006,X,n=12)
    tower.cylinder((0,0,pivot),.024,.854,'664138',.005,X,n=12)
    bell = Part('Campana',tower,(0,0,pivot))
    # Start on the inside of the crown, roll under the lip and return
    # up the outer wall. The two raised mouldings follow the same profile.
    bell.turn((0,0,0),[
        (-.154,.024),(-.154,.066),(-.178,.08),(-.258,.096),
        (-.348,.126),(-.415,.148),(-.466,.179),(-.489,.186),
        (-.493,.21),(-.477,.219),(-.452,.216),(-.444,.209),
        (-.424,.185),(-.415,.181),(-.406,.173),(-.397,.166),
        (-.354,.15),(-.345,.154),(-.338,.151),(-.335,.145),
        (-.238,.128),(-.227,.133),(-.22,.13),(-.216,.124),
        (-.178,.119),(-.139,.083),(-.127,.034),
    ],'F4A638',32)
    # The bronze eye surrounds the axle with a fraction of a millimetre
    # of clearance. Keep the centre open, including at the end faces.
    count = 32
    eye = [(-.053,.0243),(-.053,.04),(-.046,.047),
           (.046,.047),(.053,.04),(.053,.0243)]
    vertices = [(r*cos(i*tau/count),r*sin(i*tau/count),z)
                for z,r in eye for i in range(count)]
    faces = []
    for j in range(len(eye)):
        for i in range(count):
            a,b = j*count+i,j*count+(i+1)%count
            faces.append((a,b,(b+count)%len(vertices),(a+count)%len(vertices)))
    bell.add(vertices,faces,GOLD,rot=X)
    bell.cylinder((0,0,-.086),.033,.099,'C57328',.008,n=12)
    bell.cylinder((0,0,-.111),.051,.026,GOLD,.005,n=16)
    clapper = Part('Battaglio',bell,(0,0,-.166))
    clapper.oval((0,0,0),.01197,GOLD,n=12)
    clapper.cylinder((0,0,-.148),.013,.302,BROWN,.004,n=10)
    clapper.oval((0,0,-.277),.046,'B25D2B',n=16)
    clapper.cylinder((0,0,-.333),.016,.054,GOLD,.004,n=10)
    return bell,clapper


# Relative angle at the sound bow, leaving 0.15 mm in the original casting.
TRAVEL = .378198
# The web player reads these three contacts at 24 fps in each eight-second loop.
PEAL = ((21,-1),(64,1),(137,-1))


def smooth(t):
    x = max(0,min(1,t))
    return x*x*(3-2*x)


def stroke(t,side):
    """Lag on the upswing, recoil at impact, then brake the headstock."""
    speed = 4.77 if side<0 else 5.42
    envelope = smooth((t+.81)/.7)*smooth((1.68-t)/.55)
    swing = .563*cos(speed*(t-.123))*exp(-1.39*max(t-.14,0))
    if t<0:
        tongue = cos(speed*(t-.086))/cos(speed*.086)
    else:
        tongue = cos(1.36*speed*t)*exp(-2.51*t)
    return swing*envelope,-TRAVEL*envelope*tongue


def chime(tower,side,concert=False):
    bell,clapper = casting(tower)
    samples = {f for f,_ in frames(1)}
    duration = max(samples)-1
    if concert:
        cues = [cue.at for cue in BELLS if cue.side==side]
        samples.update(1+t*FPS for t in cues)
    else:
        cues = [(k+i)/FPS for k in range(0,duration,8*FPS)
                for i,s in PEAL if s==side]
    for f in sorted(samples):
        t = (f-1)/FPS
        swing,angle = map(sum,zip(*(stroke(t-at,side) for at in cues)))
        bell.key(f,rot=(0,-side*swing,0))
        clapper.key(f,rot=(0,-side*angle,0))
    linear([bell,clapper])
