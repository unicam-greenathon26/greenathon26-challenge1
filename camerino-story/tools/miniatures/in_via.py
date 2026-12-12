"""Architectural details visible from the swift's circling camera.

An imagined pre-2016 festival view of Santa Maria in Via. The public walk
uses one batched mesh for this building, including the open belfry.
"""
from math import cos, sin, pi, tau
from random import Random

from actors import BROWN, GOLD, IVORY
from model import X

BRICK = 'DA996C'
LIME = 'FCD8A4'
SHADE = 'B87350'
BAND = 'EDB680'
LEAD = '687383'


def belfry(p,x=-1.982,y=.94):
    """Octagonal shaft, open arched lights and a ribbed dome."""
    rot = (0,0,pi/8)
    p.turn((x,y,0),[(0,.418),(.156,.418),(.166,.397),(2.776,.397),
                    (2.842,.411)],BRICK,8,rot)
    for z,r,h,c in (
        (.18,.426,.106,BAND),(1.38,.417,.058,BAND),(2.172,.427,.106,BAND),
        (2.733,.418,.058,SHADE),(2.782,.435,.048,LIME),(2.846,.418,.086,BAND),
        (3.594,.412,.12,BRICK),(3.654,.443,.068,LIME),(3.711,.42,.064,BAND),
    ):
        p.cylinder((x,y,z),r,h,c,min(.008,h*.22),rot,n=8)
    r = .119
    arch = [(r*cos(pi-i*pi/12),3.374+r*sin(i*pi/12)) for i in range(13)]
    opening = [(-.152,2.847),(-r,2.847),*arch,(r,2.847),(.152,2.847),
               (.152,3.567),(-.152,3.567)]
    for k in range(8):
        a = k*pi/4
        def at(u,v,z):
            return x+u*cos(a)+v*sin(a),y+u*sin(a)-v*cos(a),z
        if k%2==0:
            p.cut(opening,0,.074,BRICK,at(0,.331,0),(0,0,a))
            p.line([at(u,.372,z) for u,z in arch],.016,LIME,7)
            for s in (-1,1):
                p.box(at(s*.136,.336,3.361),(.069,.106,.034),BAND,.004,(0,0,a))
        else:
            p.box(at(0,.332,3.213),(.311,.074,.713),BRICK,.005,(0,0,a))
            p.box(at(0,.371,3.213),(.212,.022,.713),BAND,.005,(0,0,a))
        for side in (-1,1):
            p.box(at(side*.133,.356,2.451),(.038,.044,.48),BAND,.005,(0,0,a))
        # The eight radial seams meet under the ball of the finial.
        p.line([at(0,.366*cos(i*pi/16),3.735+.379*sin(i*pi/16))
                for i in range(9)],.012,'90A2A8',7)
    p.turn((x,y,3.733),[(.377*sin(i*pi/20),.363*cos(i*pi/20))
                         for i in range(10)]+[(.377,.003)],LEAD,24)
    p.turn((x,y,4.087),[(0,.063),(.047,.063),(.054,.028),(.172,.015)],BROWN,12)
    p.oval((x,y,4.162),.039,GOLD,n=12)
    p.stick((x-.055,y,4.211),(x+.055,y,4.211),.01,BROWN,8)
    p.box((x,y,3.467),(.74,.065,.077),BROWN,.008)
    p.turn((x,y,3.043),[(0,.174),(.018,.178),(.053,.151),(.143,.107),
                        (.279,.089),(.315,.069),(.331,.028),(.399,.018)],'8C6844',18)
    p.cylinder((x,y,3.063),.179,.012,GOLD,.004,n=18)
    p.stick((x,y,2.986),(x,y,3.1),.012,BROWN)
    p.oval((x,y,3.003),.028,GOLD,n=10)


def returns(p):
    """Continue the brick and cornice around the three less visible walls."""
    rng = Random(4965)
    for x,y,a,width,bays in [
        (1.678,.922,pi/2,2.13,3),(-1.678,.922,-pi/2,2.13,3),
        (0,1.987,pi,3.356,4),
    ]:
        rot = (0,0,a)
        def panel(u,v,z,w,d,h,colour,bevel=.004):
            place = x+u*cos(a)+v*sin(a),y+u*sin(a)-v*cos(a),z
            p.box(place,(w,d,h),colour,bevel,rot,seg=1)
        for z,h,d,c in [(.144,.29,.098,BAND),(.295,.04,.131,LIME),
                        (1.996,.088,.087,BAND),(2.066,.054,.107,LIME),
                        (3.595,.094,.084,BAND),(3.668,.04,.116,SHADE),
                        (3.715,.065,.132,LIME),(3.776,.044,.138,BAND)]:
            panel(0,0,z,width+.117,d,h,c)
        pitch = (width-.213)/bays
        for i in range(bays+1):
            u = pitch*(i-bays/2)
            for bottom,top in ((.304,1.973),(2.076,3.573)):
                panel(u,.016,(bottom+top)/2,.125,.061,top-bottom,'E4AC7C')
                panel(u,.026,top-.038,.166,.074,.068,BAND)
                panel(u,.033,top-.084,.144,.069,.021,LIME)
            if i>=bays:
                continue
            u += pitch/2
            # A recessed panel with a pale sill, centre mullion and
            # two differently lit panes. Leave the tower abutment clear.
            if x<0 and i==1:
                continue
            panel(u,.008,2.987,.337,.042,.575,'EDB884')
            panel(u,.029,2.994,.242,.023,.47,'423D3B')
            for side in (-1,1):
                panel(u+.053*side,.039,2.992,.083,.012,.417,'677D80' if side>0 else '526A71',0)
            panel(u,.049,3.038,.232,.021,.022,'352F30')
            panel(u,.017,2.702,.424,.129,.054,LIME)
            panel(u,.016,3.287,.391,.089,.044,BAND)
            for row in range(34):
                h = .387+.092*row
                if 2.599<h<3.397 or 1.822<h<2.266:
                    continue
                count = 2 if row%2 else 3
                for j in range(count):
                    if rng.random()<.563:
                        continue
                    panel(u+.164*(j-(count-1)/2),.001,h,.152,.014,.078,
                          rng.choice(('D59464','EBAD7B','DB9063','E9A673')),0)


def dial(p,y,z):
    """Ivory dial with sixty minute marks and thin radial Roman figures."""
    from model import Part
    ink = '2D2835'
    p.cylinder((0,y,z),.313,.064,'C7895F',.015,X,n=64)
    p.cylinder((0,y-.029,z),.294,.037,LIME,.009,X,n=64)
    p.cylinder((0,y-.048,z),.279,.028,IVORY,.007,X,n=72)
    p.cylinder((0,y-.061,z),.19,.006,'CF9B63',.002,X,n=56)
    p.cylinder((0,y-.065,z),.187,.006,'F9E7C5',.002,X,n=56)
    for k in range(60):
        a = k*tau/60
        height = .022 if k%5==0 else .011
        p.box((.261*sin(a),y-.063,.261*cos(a)+z),(.004,.004,height),ink,0,(0,a,0))
    for k,numeral in enumerate(('XII','I','II','III','IV','V','VI','VII','VIII','IX','X','XI')):
        a = k*tau/12
        def stroke(x1,z1,x2,z2):
            def tip(x,h):
                return x*cos(a)+h*sin(a),y-.064,z+h*cos(a)-x*sin(a)
            p.stick(tip(x1,z1),tip(x2,z2),.003,ink,6)
        sizes = [.014 if letter=='I' else .032 for letter in numeral]
        cursor = -.5*sum(sizes)
        for letter,w in zip(numeral,sizes,strict=True):
            u = cursor+.5*w
            cursor += w
            if letter=='I':
                stroke(u,.201,u,.241)
                for h in (.201,.241):
                    stroke(u-.004,h,u+.004,h)
            else:
                for s in (-1,1):
                    stroke(u+s*.012,.241,u-(s*.012 if letter=='X' else 0),.201)

    for name,length,breadth,depth,angle in (
        ('Ore',.139,.014,.078,-.96),('Minuti',.204,.009,.101,1.047),
    ):
        hand = Part(name,p,(0,y-depth,z),(0,angle,0))
        hand.stick((0,0,-.049),(0,0,length*.88),breadth*.63,ink,9)
        hand.oval((0,0,-.051),(.014,.007,.018),ink,n=10)
        hand.cut([(-breadth,.54*length),(0,.308*length),(breadth,.54*length),
                  (.38*breadth,.83*length),(0,length),(-.38*breadth,.83*length)],
                 0,.012,ink)
        hand.oval((0,-.005,.54*length),(breadth*.46,.003,.008),GOLD,n=8)
    p.cylinder((0,y-.094,z),.022,.069,'A77039',.003,X,n=16)
    p.oval((0,y-.131,z),.016,GOLD,n=14)


def facade(p):
    """Stagger whole courses of lime brick around the doorway and clock."""
    rng = Random(1503)
    for row in range(37):
        z = .374+row*.089
        for col in range(-9,10):
            x = .168*(col+.5*(row%2))
            if abs(x)>1.595 or 1.804<z<2.244 or (abs(x)<.68 and z<1.774):
                continue
            if (abs(x)<.322 and 2.296<z<2.81) or x*x+(z-3.323)**2 < .312**2:
                continue
            if rng.random()>.39:
                continue
            p.box((x,-.143,z),(.159,.013,.081),
                  rng.choice(('D99365','EEAF7E','E69E6F','E6A578','D89269')),0)
    # Raised horizontal bands divide the recessed brick panels. The
    # mouldings project farther at the tops of the four pilasters.
    for side in (-1,1):
        for z in (.576,1.574,2.489,3.319):
            p.box((side*1.127,-.144,z),(.627,.064,.04),BAND,.003,seg=1)
        for x in (side*.762,side*1.499):
            for top in (1.876,3.672):
                for i in (-1,0,1):
                    p.box((x+.067*i,-.287,top-.177),(.026,.023,.073),
                          'EDB680',.009,seg=1)
                for s in (-1,1):
                    p.cylinder((x+.087*s,-.316,top-.089),.044,.048,LIME,.007,X,n=12)
                    p.cylinder((x+.087*s,-.336,top-.089),.021,.018,SHADE,.003,X,n=10)
        p.box((side*.33,-.177,2.931),(.047,.088,.152),BAND,.01)
        p.stick((side*.333,-.207,2.865),(side*.414,-.207,2.99),.023,LIME,7)
    p.box((0,-.183,2.965),(.89,.092,.057),BAND,.011)
    p.box((0,-.22,2.996),(.956,.042,.022),LIME,.005)
    for r,depth,tint in ((.046,.176,BAND),(.036,.191,LIME),(.017,.208,SHADE)):
        p.cylinder((0,-depth,2.892),r,.034,tint,.004,X,n=14)
    # A stone step at the top of the pediment carries the finial.
    p.box((0,-.192,4.382),(.316,.186,.075),BAND,.01)
    p.box((0,-.198,4.426),(.173,.156,.066),LIME,.009)
    p.turn((0,-.172,4.445),[(0,.073),(.041,.058),(.067,.041),(.099,.04)],BROWN,14)
    p.oval((0,-.172,4.551),.045,GOLD,n=12)
