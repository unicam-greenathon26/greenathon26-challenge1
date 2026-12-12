"""Hand-painted figures and street furniture give the model a human scale."""
from math import cos, sin, radians
from random import Random

from duomo import piccione
from model import Part
from piazza import bouquet, bench, lantern, orange
from village import Street


def figure(p, colour, hat, looking):
    skin = 'BC7654' if hat else 'F5BA8B'
    hair = '54372B'
    trousers = '25394A'
    for side in (-1,1):
        p.stick((side*.118,side*.057,.12),(side*.09,0,.91),.089,trousers,10)
        p.oval((side*.118,side*.057-.045,.084),(.109,.17,.096),hair,n=10)
        elbow = (side*.264,-.105,1.08)
        hand = (side*.196,-.332,1.236) if looking else (side*.246,-.068,.804)
        p.stick((side*.185,0,1.376),elbow,.083,colour)
        p.stick(elbow,hand,.072,colour)
        p.oval(elbow,.081,colour,n=10)
        p.oval(hand,.083,skin,n=10)
    p.turn((0,0,0),[(.781,.239,.167),(1.17,.213,.183),
                      (1.356,.242,.161),(1.466,.119,.099)],colour,14)
    p.oval((0,-.041,1.59),(.158,.169,.207),skin,n=12)
    p.oval((0,.027,1.671),(.178,.152,.162),hair,n=12)
    if hat:
        p.cylinder((0,-.026,1.764),.285,.051,'FFE0A6',n=16)
        p.cylinder((0,-.026,1.834),.168,.148,'F3C47A',n=16)
        p.cylinder((0,-.026,1.804),.173,.045,hair,n=16)
    if looking:
        p.box((0,-.359,1.24),(.321,.168,.218),trousers,.023)
        p.oval((0,-.455,1.23),.089,'171F36',n=10)
    else:
        p.box((0,.155,1.096),(.33,.216,.44),'A15538',.08)
        p.box((0,.281,1.063),(.24,.041,.19),'D78A58',.023)


def visitors(ridge):
    street = Street(49)
    dress = ('C54435','175674','F5C357','F2E5C4','237863','744763')
    rng = Random(737)

    def put(shape, x, y, angle, size, lift, *style):
        site = x,y,ridge.height(x,y)+lift
        street.instance(shape, site, radians(angle), size, None, *style)

    def pair(x, y, yaw, lift=.44):
        a = radians(yaw)
        for i in (-1,1):
            u,v = x+i*.805*cos(a),y+i*.805*sin(a)
            put(figure,u,v,yaw-13*i,rng.uniform(1.05,1.31),lift,
                rng.choice(dress),i>0,i<0)

    pair(13,-6,111)
    pair(19,5,45)
    pair(-139,32,175)
    pair(-414,-223,115)
    pair(-399,-228,143)
    pair(-606,-293,164,.23)
    pair(-757,-644,-64)
    pair(-791,-765,-143,-.04)

    for x,y in [(15,10),(22,-16),(-408,-207),(-391,-230),(-754,-642)]:
        put(lantern,x,y,0,1.32,.21)
        put(bouquet,x-.87,y,0,1.34,.31)
    for x,y in [(19,-14),(-417,-215),(-391,-233),(-149,26),(-126,37),(-759,-640)]:
        put(orange,x,y,0,1.21,.357)
    for x,y,yaw in [(-147,25,204),(-413,-211,-57),(15,8,157),(-785,-760,-37)]:
        put(bench,x,y,yaw,1.32,.347 if x>-750 else -.075)
    for x,y,yaw in [(-404,-227,2.1),(-405,-228,3.8),(16,1,.46)]:
        base = Part('Pigeon perch',at=(x,y,ridge.height(x,y)+.41))
        piccione(base,0,0,yaw,1.66,yaw)
