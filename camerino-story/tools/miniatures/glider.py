"""An enchanted folded map carries the guide on the longer festival trips."""
from math import acos, atan2, cos, hypot, pi, sin, tau

from model import Part, frames

CREAM = 'FFF2BB'
FOIL = 'F8BD42'
GOLD = 'B87322'
INK = '123A60'
BLUE = '1779A1'
TURQUOISE = '25B8BD'
RUBY = 'D34125'
HEIGHT = .269


def balance(guide):
    """Absorb heave at the knees. Both boot soles stay flat on the paper."""
    for f,t in frames(1):
        breath = sin(t*2)
        hip = .896+.038*breath
        guide.root.key(f,at=(0,0,hip))
        guide.top.key(f,rot=(.227+.039*breath,.108*cos(t),-.211+.056*sin(t*2)))
        guide.head.key(f,rot=(-.358+.059*cos(t*2),-.104*cos(t),.23+.151*sin(t)))
        for s,(thigh,shin,foot),(upper,lower) in zip((-1,1),guide.legs,guide.arms):
            # Two links of length .44, with the left foot slightly forward.
            y,dz = s*.179, hip-.176
            bend = 2*acos(hypot(y,dz)/.88)
            angle = atan2(y,dz)-bend/2
            thigh.key(f,rot=(angle,0,0))
            shin.key(f,rot=(bend,0,0))
            foot.key(f,rot=(-angle-bend,0,0))
            upper.key(f,rot=(.364*s-.109,-s*(.869+s*.121+.138*sin(t*3+s)),s*.297))
            lower.key(f,rot=(-.719+.167*sin(3*t+s),-.253*s,.147*s))


def rest(ride, glider):
    # The glider and rider share one GLB. Keep a nonsingular transform while
    # the paper is stowed, so all four NLA actions can blend in the viewer.
    for f in (1,97):
        ride.key(f,at=(0,0,0),rot=(0,0,0))
        glider.key(f,scale=.00001)


def float_on_air(ride, glider):
    for f,t in frames(1):
        heave = HEIGHT+.026*sin(t*2)+.014*sin(t*3+.73)
        ride.key(f,at=(0,0,heave),rot=(-.037+.021*sin(t*3),.038*cos(t),0))
        glider.key(f,scale=1)


def paper(p, contour, top, colour, thickness=.008, edge=GOLD):
    """Cut a thin, two-sided piece from a horizontal sheet."""
    n = len(contour)
    area = sum(x*contour[(i+1)%n][1]-y*contour[(i+1)%n][0]
               for i,(x,y) in enumerate(contour))
    flat = contour if area>0 else list(reversed(contour))
    p.add([(x,y,top) for x,y in flat],[tuple(range(n))],colour)
    if thickness:
        p.add([(x,y,top-thickness) for x,y in flat],[tuple(reversed(range(n)))],edge)
        for i,(x,y) in enumerate(flat):
            u,v = flat[(i+1)%n]
            p.add([(x,y,top),(x,y,top-thickness),(u,v,top-thickness),(u,v,top)],
                  [(0,1,2,3)],edge)


def compass(p,x,y,size,z):
    p.cylinder((x,y,z),size,.008,FOIL,.003,n=28)
    p.cylinder((x,y,z+.004),size*.878,.006,INK,.002,n=28)
    for i in range(8):
        a = i*tau/8
        tip = .978 if i%2==0 else .533
        for sign,col in ((-1,FOIL),(1,CREAM)):
            u = x+size*tip*sin(a)
            v = y+size*tip*cos(a)
            paper(p,[(x,y),(u,v),(x+.23*size*sin(a+sign*.651),y+.23*size*cos(a+sign*.651))],
                  z+.008,col,0)
    p.cylinder((x,y,z+.009),size*.174,.005,RUBY,.001,n=12)


def deck(ride):
    """A stable strip between the two folded wings. Forward is Blender -Y."""
    p = Part('Glider',ride)
    paper(p,[(0,-.839),(.231,-.503),(.231,.608),(0,.528),(-.231,.608),(-.231,-.503)],
          -.016,INK,.046,BLUE)
    paper(p,[(0,-.808),(.22,-.484),(.22,.581),(0,.503),(-.22,.581),(-.22,-.484)],
          -.008,FOIL)
    paper(p,[(0,-.774),(.21,-.469),(.21,.555),(0,.481),(-.21,.555),(-.21,-.469)],
          0,CREAM)
    for side in (-1,1):
        p.line([(0,-.833,.001),(.219*side,-.489,0),(.22*side,.578,0)],
               .008,GOLD,n=7)
        p.line([(.202*side,-.43,.004),(.202*side,.441,.004)],.0052,RUBY,n=7)
        for j in range(3):
            y = .491-j*.039
            p.stick((side*.121,y-.036,.003),(side*.176,y-.009,.003),
                    .007,FOIL if j==1 else TURQUOISE,n=6)
    compass(p,0,.345,.128,.004)
    compass(p,0,-.498,.114,.004)
    return p


def wings(p):
    for side in (-1,1):
        # At street scale even the outer crease stays within the 1.1 m
        # clearance on either side of the route.
        wing = Part('Wing fold',p,(side*.221,0,-.019),scale=(.912,.963,1))
        def cut(outline,z,col,thickness=0):
            paper(wing,[(side*x,y) for x,y in outline],z,col,thickness,INK)
        # Each half shows a blue lining under a cream sheet, with the
        # dashed trail and two stops printed on either side of the fold.
        cut([(0,-.496),(.541,.369),(.462,.514),(.218,.392),(.104,.591),(0,.578)],
            .009,BLUE,.029)
        cut([(.013,-.452),(.514,.359),(.444,.467),(.207,.346),(.098,.553),(.013,.534)],
            .012,FOIL)
        cut([(.024,-.419),(.489,.355),(.441,.433),(.199,.313),(.081,.495),(.024,.489)],
            .014,CREAM)
        cut([(.021,-.45),(.535,.37),(.411,.297)],.019,TURQUOISE)
        cut([(.024,-.427),(.364,.238),(.121,.063)],.021,'FFDB86')
        cut([(.012,.403),(.223,.138),(.423,.417),(.196,.319),(.076,.501),(.012,.487)],
            .017,'8BC681')
        cut([(.074,.529),(.216,.355),(.467,.478),(.456,.503),(.217,.386),(.098,.564)],
            .022,RUBY)
        sign = side*.375
        wing.cylinder((sign,.281,.022),.084,.005,CREAM,.002,n=16)
        wing.cylinder((sign,.281,.025),.067,.006,INK,.002,n=16)
        for j in range(3):
            wing.box((sign+(j-1)*.031,.289,.03),(.021,.082-.024*abs(1-j),.006),FOIL,.001)
        for j in range(13):
            def dash(t):
                return (side*(.106+.052*sin(t*.71)+.011*t),-.239+.041*t,.024)
            # Shift the first dash off the narrow leading edge.
            if j<3:
                continue
            wing.stick(dash(j),dash(j+.62),.007,RUBY,n=7)
            if j in (5,11):
                wing.cylinder(dash(j),.024,.008,INK,.002,n=12)
        # The outside edge folds up into a second small plane.
        tip = Part('Wing tip',wing,(side*.536,.367,0),(0,0,side*.553))
        paper(tip,[(0,0),(side*.09,.079),(side*.09,.189),(0,.172)],
              .006,INK,.012,BLUE)
        paper(tip,[(side*.01,.029),(side*.078,.095),(side*.078,.164),(side*.015,.152)],
              .009,FOIL,0)
        for f,t in frames(2):
            wave = .042*sin(3*t-.61)+.023*sin(5*t+1.123*side)
            wing.key(f,rot=(0,-side*(.222+wave),0))
            tip.key(f,rot=(0,-side*(.782+.084*sin(5*t+side)),side*.553))
