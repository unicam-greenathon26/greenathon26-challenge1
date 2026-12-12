"""Twin cathedral bells on bronze pivots for the tabletop, walk and aerial view."""
from math import cos, sin, tau

from actors import BROWN, GOLD
from model import Part, X, frames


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
    clapper.cylinder((0,0,-.148),.013,.302,BROWN,.004,n=10)
    clapper.oval((0,0,-.277),.046,'B25D2B',n=16)
    clapper.cylinder((0,0,-.333),.016,.054,GOLD,.004,n=10)
    return bell,clapper


def chime(tower,side):
    bell,clapper = casting(tower)
    for f,t in frames(2):
        a = (5 if side<0 else 6)*t + side*.924
        amplitude = .417 + .112*cos(2*t+side)
        bell.key(f,rot=(0,amplitude*sin(a),0))
        clapper.key(f,rot=(0,-.18*sin(a-.875),0))
