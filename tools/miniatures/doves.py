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

def face(body):
    head = Part('Colombino',body)
    head.oval((0,.006,.02),(.115,.114,.139),JADE,(.209,0,0),n=20)
    # The low feathers start purple, the bib starts green. Both change hue
    # at grazing angles under the same light when seen from the other side.
    for row in range(2):
        for j in range(12):
            theta = -.143+2*pi*(j+.5*row)/12
            at = (.103*sin(theta),.009-.104*cos(theta),-.029+.035*row)
            head.oval(at,(.034,.010,.034),JADE if row else VIOLET,
                      (.32-.17*row,.19,theta),n=10)
    head.oval((0,-.006,.122),(.113,.118,.112),'485976',n=24)
    for s in (-1,1):
        centre = Vector((s*.092,-.069,.138))
        gaze = Vector((s*.812,-.561,.153))
        head.oval(centre,.03,INK,n=14)
        head.oval(centre+.0055*gaze,.027,IRIS,n=18)
        head.oval(centre+.015*gaze,.0203,'160B22',n=16)
        head.oval(centre+.032*gaze+Vector((0,-.004,.008)),.0068,'FFF5DB',n=9)
    head.turn((0,-.107,.11),
              [(0,.039,.025),(.041,.032,.022),(.08,.021,.015),(.106,.009,.009),(.112,.004,.004)],
              INK,14,(pi/2+.319,0,0))
    head.turn((0,-.107,.105),
              [(0,.032,.013),(.03,.028,.011),(.071,.018,.009),(.097,.006,.003)],
              '493646',12,(pi/2+.377,0,0))
    head.oval((0,-.13,.124),(.028,.03,.015),'FBEAD4',(.149,0,0),n=12)
    return head

# Two short visual fixations before a very fast approach to the grain.
# Each peck gets its own bearing. The last three poses are the recovery.
TIMING = ((-21,0),(-15,.208),(-12,.208),(-7,.553),(-4,.553),
          (0,1),(3,.646),(7,.471),(13,-.061),(19,0))
SEEDS = (.176,-.183,0)
FIRST = (58,20)


def approach(delta):
    for (a,start),(b,end) in zip(TIMING,TIMING[1:]):
        if a<=delta<=b:
            t = (delta-a)/(b-a)
            return start+(end-start)*t*t*(3-2*t)
    return 0


def visitor(base,x,y,yaw,size,index):
    feet = stand(base,x,y,yaw,size)
    body = plumage(feet)
    head = face(body)
    # Solve the vertical extension of the neck to meet the TOP of a kernel
    # with the actual lowest vertex of the bill. The grain is made in the
    # foot frame, so the two birds can differ in size or ground orientation.
    pitch, lean = .635,.437
    trunk = Euler((lean,0,0)).to_matrix()
    skull = Euler((pitch,0,0)).to_matrix()
    neck = Vector((0,-.116,.061))
    bill = min((trunk@(neck+skull@v) for v in head.points),key=lambda p:p.z)
    gap = .0245-body.obj.location.z-bill.z
    correction = trunk.transposed()@Vector((0,0,gap))
    for angle in SEEDS:
        point = Euler((0,0,angle)).to_matrix()@bill
        feet.turn((point.x,point.y,0),[(0,.011,.007),(.005,.017,.01),
                  (.015,.021,.014),(.021,.016,.009),(.024,.009,.006)],
                  'FFC256',10,(0,0,angle))
    for f,t in frames(1):
        age = f-1-FIRST[index]
        cycle = (age+32)//64
        delta = age-64*cycle
        dip = approach(delta)
        u = t+.75*index
        free = min(1,max(0,(abs(delta)-12)/11))
        free = free*free*(3-2*free)
        swivel = SEEDS[cycle%3]*(1-free)
        body.key(f,rot=(lean*dip+.028*free*sin(5*u),0,swivel))
        head.key(f,at=neck+correction*dip,rot=(pitch*dip+free*(.049*sin(8*u)-.122),
                 .118*free*sin(4*u),.47*free*cos(3*u)))
    linear([body,head])


def square(base):
    visitor(base,1.335,-1.686,-1.299,1.123,0)
    visitor(base,.148,-2.077,1.742,.941,1)
    for x,y in [(.501,-1.801),(.776,-1.954),(.581,-1.641),(.824,-1.722),(.735,-2.086)]:
        base.oval((x,y,.097),(.026,.017,.014),'FFD887',n=8)
