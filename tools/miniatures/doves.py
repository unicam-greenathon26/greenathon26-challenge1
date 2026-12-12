"""Close-up rock pigeons for Piazza Cavour. Distances are in set metres."""
from math import cos, sin, pi
from mathutils import Euler, Vector

from model import frames, linear, Part

SLATE = '30425D'
FLANK = '94A7BC'
INK = '212139'
ROSE = 'CC4B53'
IRIS = 'F79A32'
JADE = '229480'
VIOLET = '864E9F'
PAVING = .083


def stand(base,x,y,yaw,size):
    feet = Part('Piccione',base,(x,y,PAVING+.00038),(0,0,yaw),size)
    for sign in (-1,1):
        a = .058*sign
        leg = (a,.009,.019)
        feet.line([leg,(a,.043,.098),(a,.019,.182)],[.014,.016,.023],ROSE,9)
        for t in range(3):
            u,v = .043*(t-1)*sign,-.084+.031*abs(t-1)
            toe = (a+u,v,.009)
            feet.line([leg,(a+u*.5,v*.48,.017),toe],[.011,.010,.008],ROSE)
            feet.oval((toe[0],v,.0085),(.008,.009,.0086),ROSE,n=9)
            feet.line([toe,(a+1.12*u,v-.015,.004)],[.006,.002],INK,6)
        feet.line([leg,(a-.013*sign,.051,.011)],[.012,.009],ROSE)
    return feet


def plumage(feet):
    body = Part('Piume',feet,(0,0,.167))
    body.oval((0,.009,.038),(.143,.222,.131),FLANK,(-.117,0,0),n=20)
    body.oval((0,.136,.092),(.097,.109,.064),'E8E3D8',n=14)
    # A spread of overlapping rectrices with a dark terminal band.
    for i in range(-3,4):
        axis = (.179,-.022*i,-.041*i)
        body.oval((i*.022,.258,.053),(.039,.147,.025),'637895',axis,n=10)
        body.oval((i*.026,.377,.074),(.029,.039,.018),SLATE,axis,n=10)
    for s in (-1,1):
        body.oval((s*.106,.036,.049),(.058,.178,.099),'788CA7',(.178,0,0),n=16)
        for j in range(5):
            body.oval(((.118-.003*j)*s,.191-j*.013,.014+.022*j),(.028,.168-j*.011,.024),
                      SLATE if j<3 else '5F7591',(.18,.18*s,.154*s),n=10)
            body.oval((s*(.147-.006*abs(j-2)),.037-.013*j,.007+.021*j),
                      (.017,.071,.022),'AAB5C4',(.47,-.07*s,.157*s),n=10)
        for k in range(2):
            # Two bars follow the curved wing rather than floating off its rim.
            line = []
            for j in range(11):
                u = .034+.043*k-.055*(j-5)/5
                v = -.063+.016*j
                x = .106+.058*max(.001,1-(u/.178)**2-(v/.099)**2)**.5
                line.append((s*x,.036+u*cos(.178)-v*sin(.178),.049+v*cos(.178)+u*sin(.178)))
            body.line(line,[.0135-.00038*(j-5)**2 for j in range(11)],INK)
    return body
