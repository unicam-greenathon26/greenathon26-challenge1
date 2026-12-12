"""Marche scenery for the festival theatre, from cobbles to bell towers."""
from math import cos, sin, tau, pi, sqrt
from random import Random

from model import Part, X, frames
from actors import IVORY, GOLD, DARK, RED, BLUE, GREEN, LEATHER, BROWN, SUN

CREAM = 'FFE1AF'
STONE = 'D89461'
LIMESTONE = 'F7C38F'
WOOD = '8C4B28'
ROOF = 'C45632'
TERRACOTTA = 'E47340'
INK = '29394B'
LAWN = 'A0B747'
LEAF = '4C8D55'
PINE = '20665C'
teams = [(RED,IVORY),(BLUE,IVORY),(GREEN,DARK)]


def stage(name, grass=True):
    """Oval wooden plinth with turned rim and a cobbled forecourt."""
    base = Part(name)
    base.turn((0,0,0), [(z,x,.74*x) for z,x in [
        (-.69,3.54),(-.67,3.7),(-.596,3.82),(-.51,3.84),
        (-.46,3.77),(-.26,3.96),(-.22,4.07),(-.13,4.11),(-.05,4.05)]], WOOD,96)
    for z,r in [(-.51,3.855),(-.235,4.053)]:
        base.turn((0,0,0), [(z-.033,r-.04,.74*(r-.04)),(z-.018,r,.74*r),
                             (z+.018,r,.74*r),(z+.033,r-.04,.74*(r-.04))],GOLD,96)
    for j in range(36):
        a = tau*j/36
        base.oval((3.891*cos(a),2.88*sin(a),-.355),.045,GOLD,n=8)
    base.turn((0,0,0),[(-.09,4,2.96),(-.06,4.1,3.03),(0,4.1,3.03),(.05,4,2.96)],
              LAWN if grass else LIMESTONE,96)
    if grass:
        rng = Random(87)
        for row in range(8):
            y = -2.42+.353*row
            for i in range(-6,7):
                x = .61*i+.30*(row%2)
                if (abs(x)+.3)**2/3.62**2 + (abs(y+.85)+.17)**2/2.09**2 < 1:
                    color = rng.choice(['DEAD86','EFBD98','E9AD82','EDBF96','F8CA9E'])
                    base.box((x,y,.046),(.60,.34,.074),color,.032,seg=1)
    return base


def shrub(p,x,y,s=1):
    for j,(u,v,r,color) in enumerate([(-.3,0,.33,PINE),(.14,.08,.42,LEAF),(.36,-.09,.235,'72AC4F'),
                                     (-.084,-.172,.28,'8CBF47')]):
        p.oval((x+u*s,y+v*s,.06+r*.59*s), (r*s,r*s,r*s*(1+j*.047)),color,n=12)


def cypress(p,x,y,h):
    p.cylinder((x,y,.32),.077,.56,WOOD,n=10)
    p.turn((x,y,.17),[(h*z,h*r) for z,r in [(0,.048),(.07,.09),(.22,.107),(.5,.086),
                                               (.74,.06),(.94,.024),(1,.006)]],PINE,14)
    for i in range(4):
        z = h*(.27+i*.162)
        k = (.087-i*.014)*h
        p.oval((x+k*(-1)**i*.42,y-k*.36,z+.135),(k,.9*k,.18*h),LEAF if i%2 else '2F7951',
               (0,.12*(-1)**i,.045),n=10)


CROWNS = [(.02,.04,.72,.34,PINE),(-.21,-.022,.64,.21,LEAF),
          (.22,.0,.72,.236,'80A946'),(.01,-.051,.844,.234,'81B63D'),
          (.028,-.208,.68,.195,'72A744')]


def tree(p,x,y,h):
    p.stick((x,y,.02),(x+.09,y,h*.66),h*.057,BROWN)
    for i in (-1,1):
        p.stick((x+.05,y,h*.38),(x+i*.19*h,y,h*.66),h*.03,WOOD)
    for a,b,c,r,tone in CROWNS:
        p.oval((x+a*h,y+b*h,c*h),(r*h,r*h,r*h*.9),tone,n=16)


def flowers(p,x,y,s=1):
    for j,color in enumerate(['F64E35','FFF6B8','FF9840','FAC943','E34432']):
        u = x+(j-2)*.103*s
        v = y+sin(j)*.065*s
        h = (.3+.085*cos(j*2.7))*s
        p.stick((x,y,.056),(u,v,h),s*.013,LEAF,5)
        p.oval((u,v,h),(.067*s,.054*s,.072*s),color,n=8)
        p.oval((u,v-.05*s,h+.026*s),.029*s,SUN,n=6)


def garden(base):
    for side in (-1,1):
        cypress(base,side*3.48,.5,1.85)
        shrub(base,side*3.28,-.35,.95)
        shrub(base,side*3.45,-.96,.79)
        shrub(base,side*2.95,-1.47,.72)
        shrub(base,side*2.59,-1.795,.49)
        flowers(base,side*3.33,-1.26)
        flowers(base,side*2.44,-1.985,.8)
        flowers(base,side*1.82,-2.36,.74)
        for i in range(5):
            a = (i+1)*.172
            base.oval((side*3.838*sin(a),-2.807*cos(a),.067),(.16,.132,.093),LEAF if i%2 else '77A641',n=9)


def arch(p,x,y,z,w,h,color,trim=None):
    """Round-headed doorway, bottom z, flush with front y."""
    r = w*.5
    spring = h-r
    curve = [(r*cos(i*pi/16),spring+r*sin(i*pi/16)) for i in range(17)]
    p.cut([(-r,0),(r,0),*curve],0,.052,color,(x,y,z))
    if trim:
        p.line([(x+u,y-.027,z+v) for u,v in [(-r,0),*reversed(curve),(r,0)]],w*.061,trim)


def window(p,x,y,z,h,shutters=True):
    w = h*.54
    p.box((x,y,z),(w,.066,h),DARK,.012,seg=1)
    p.box((x,y-.034,z),(w*.71,.023,h*.78),'638A89',.006,seg=1)
    p.box((x,y-.052,z),(w*.09,.03,h*.9),INK,0)
    p.box((x,y-.057,z+h*.08),(w,.035,.034),INK,0)
    p.box((x,y-.039,z-h*.5),(w*1.48,.132,.064),CREAM,.013,seg=1)
    if shutters:
        for i in (-1,1):
            p.box((x+i*w*.706,y-.02,z),(w*.315,.074,h*.963),'235859',.012,seg=1)


def roof(p,x,y,z,w,d,h=.38):
    p.box((x,y,z),(w+.11,d+.1,.102),CREAM,.02)
    p.box((x,y,z+.09),(w+.23,d+.25,.13),ROOF,.033)
    p.add([(-w/2,-d/2,0),(w/2,-d/2,0),(w/2,d/2,0),(-w/2,d/2,0),(-w*.26,0,h),(w*.26,0,h)],
          [(3,2,1,0),(0,1,5,4),(1,2,5),(2,3,4,5),(3,0,4)],TERRACOTTA,(x,y,z+.138))
    p.stick((x-w*.26,y,z+.14+h),(x+w*.26,y,z+.14+h),.044,ROOF)
    # Rounded terra cotta tiles along the eaves.
    n = round(w/.129)
    for j in range(n):
        xx = x+((j+.5)/n-.5)*(w+.194)
        p.stick((xx,y-d/2-.138,z+.121),(xx,y-d/2+.011,z+.145),.055,TERRACOTTA,7)


def casa(base,x,y,w,h,tone=STONE,turn=0):
    p = Part('Casa',base,(x,y,.05),(0,0,turn))
    p.box((0,.48,h*.5),(w,.96,h),tone,.037)
    p.box((0,.48,.12),(w+.06,1.022,.233),LIMESTONE,.026)
    p.box((0,.48,.99),(w+.08,1.04,.07),CREAM,.013)
    arch(p,0,-.045,.013,.416,.792,BROWN,IVORY)
    p.oval((.135,-.094,.411),.032,GOLD,n=9)
    for x in (-.31*w,.31*w):
        window(p,x,-.03,.571,.346,False)
    levels = int((h-.95)/.64)
    for i in range(levels):
        for j in (-1,1):
            window(p,j*.218*w,-.03,1+(i+.5)*(h-1)/levels,.426)
    roof(p,0,.48,h,w,.96,.275)
    p.box((w*.317,.52,h+.344),(.209,.24,.573),tone)
    p.box((w*.317,.52,h+.644),(.285,.31,.095),ROOF)


def belltower(base,x,y,h):
    p = Part('Campanile',base,(x,y,.058))
    p.box((0,0,h/2),(.84,.823,h),STONE,.04)
    for z,side,thickness in [(h,.971,.148),(h-.106,.89,.06),(h-.74,.913,.084),(h-1.42,.97,.087)]:
        p.box((0,0,z),(side,side,thickness),CREAM,.016)
    for a in range(4):
        side = Part('Belfry',p,rot=(0,0,a*pi/2))
        arch(side,0,-.417,h-.639,.39,.539,INK,CREAM)
        side.cylinder((0,-.44,h-1.074),.272,.062,IVORY,.02,X,30)
        side.cylinder((0,-.48,h-1.074),.224,.037,'FFF6DD',.013,X,28)
        side.stick((0,-.511,h-1.074),(-.08,-.511,h-.999),.015,DARK)
        side.stick((0,-.51,h-1.074),(.116,-.51,h-.97),.019,DARK)
        for i in range(12):
            t = i*tau/12
            side.oval((.185*cos(t),-.508,h-1.074+.185*sin(t)),.014,WOOD,n=6)
    bell = Part('Tolling bell',p,(0,-.485,h-.235))
    bell.turn((0,0,0),[(-.248,.137),(-.216,.143),(-.204,.113),(-.124,.087),(-.055,.065),(-.04,.028)],GOLD,20)
    bell.oval((0,0,-.26),.049,BROWN)
    bell.cylinder((0,0,-.032),.019,.097,LEATHER)
    for f,t in frames():
        bell.key(f,rot=(0,.34*sin(t*5+x),0))
    p.turn((0,0,h),[(.056,.452),(.147,.418),(.31,.341),(.416,.245),(.477,.104),(.561,.084)],'4C6772',24)
    p.oval((0,0,h+.579),.078,SUN)
    p.stick((0,0,h+.59),(0,0,h+.867),.024,GOLD)
    p.stick((-.096,0,h+.763),(.096,0,h+.763),.022,GOLD)


def cathedral(base,x,y,s):
    p = Part('Twin towers',base,(x,y,.025),(0,0,-.095),s)
    for sign in (-1,1):
        belltower(p,sign*1.103,.463,3.94)
    p.box((0,.476,1.315),(2.49,1.216,2.566),LIMESTONE,.036)
    for i in range(-2,3):
        arch(p,i*.587,-.16,.058,.466,.866,INK,IVORY)
        window(p,i*.577,-.153,1.717,.529,False)
    for x in (-.93,-.363,.363,.93):
        p.cylinder((x,-.232,1.712),.063,1.205,IVORY,n=10)
    p.box((0,-.18,1.069),(3.18,.225,.124),IVORY)
    p.cut([(-1.61,2.42),(1.61,2.42),(0,3.184)],0,.37,CREAM,(0,-.126,0))
    p.cut([(-1.137,2.51),(1.137,2.51),(0,3.053)],0,.04,LIMESTONE,(0,-.325,0))
    for sign in (-1,1):
        p.stick((0,-.313,3.184),(sign*1.667,-.313,2.41),.063,IVORY)
    p.box((0,-.28,2.395),(3.18,.247,.111),IVORY)
    p.cylinder((0,-.352,2.733),.133,.06,GOLD,.013,X)


def garland(p,a,b,number=9,sag=.35):
    def point(t):
        return tuple(v*(1-t)+w*t-(sag*4*t*(1-t) if i==2 else 0)
                     for i,(v,w) in enumerate(zip(a,b)))
    p.line([point(i/24) for i in range(25)],.017,BROWN)
    for i in range(number):
        x,y,z = point((i+.5)/number)
        w = (b[0]-a[0])*.38/number
        flag = Part('Bunting',p,(x,y,z))
        flag.cut([(-w,0),(0,-.348),(w,0)],0,.024,(RED,IVORY,BLUE,GOLD,GREEN)[i%5])
        for f,t in frames(6):
            flag.key(f,rot=(.223*sin(3*t-i*.7)+.09*sin(5*t-i*.9),.076*cos(t*3+i),0))


def volume(p, pos, yaw, color, size=1):
    book = Part('Bound volume',p,pos,(0,0,yaw),size)
    book.box((0,0,.113),(.96,.674,.174),IVORY,.032)
    for z in (.023,.205):
        book.box((0,0,z),(1.043,.741,.058),color,.021)
    book.box((0,-.33,.115),(1.046,.115,.22),color,.046)
    for x in (-.43,-.338,.338,.43):
        book.box((x,-.393,.114),(.029,.021,.188),GOLD,.009,seg=1)
    book.box((0,-.393,.114),(.344,.022,.091),GOLD,.008)
    book.box((0,-.407,.114),(.296,.01,.054),BROWN,.003,seg=1)
    return book


def flowerbox(p,x,y,z):
    p.box((x,y,z),(.655,.235,.164),WOOD,.019)
    p.box((x,y,z+.061),(.702,.254,.067),LEATHER,.01)
    for i in range(5):
        p.oval((x-.245+.123*i,y-.058,z+.093),(.121,.101,.118),LEAF if i%2 else PINE,n=10)
        p.oval((x-.245+.123*i,y-.14,z+.169+.04*cos(i*2)),.062,RED if i%3 else IVORY,n=9)


def basilica(base):
    # The four columns and single campanile of San Venanzio.
    p = Part('San Venanzio',base,(0,1.14,.043))
    p.box((0,.584,1.378),(3.778,1.28,2.669),STONE,.047)
    p.box((1.31,.751,2.143),(.914,.849,4.228),LIMESTONE,.055)
    for z in (3.218,4.118,4.234):
        p.box((1.31,.751,z),(1.095,1.03,.123),CREAM,.021)
    arch(p,1.31,.307,3.346,.498,.625,INK,CREAM)
    p.turn((1.31,.763,4.251),[(0,.47),(.19,.328),(.238,.111)],ROOF,16)
    p.stick((1.31,.76,4.485),(1.31,.76,4.731),.023,GOLD)
    p.stick((1.222,.76,4.652),(1.402,.76,4.652),.019,GOLD)
    for j in range(3):
        p.box((0,-.327,.066+j*.135),(4.34-j*.204,1.54-j*.234,.159),CREAM,.026)
        arch(p,(j-1)*1.233,-.084,.433,.672,1.556,WOOD,CREAM)
    for j in range(4):
        x = (j-1.5)*1.2
        p.turn((x,-.638,0),[(.365,.218),(.56,.211),(.594,.166),(2.423,.141),
                             (2.47,.183),(2.511,.215)],IVORY,20)
        p.box((x,-.638,2.575),(.459,.421,.152),CREAM,.017)
    p.box((0,-.2,2.738),(4.369,1.656,.257),CREAM,.041)
    p.cut([(-2.282,2.8),(2.282,2.8),(0,3.767)],0,1.99,STONE,(0,-.1,0))
    p.box((0,-1.092,2.829),(4.617,.176,.129),IVORY)
    for sign in (-1,1):
        p.stick((sign*2.293,-1.094,2.836),(0,-1.094,3.793),.086,IVORY)
    p.stick((0,-1.044,3.782),(0,-1.044,4.196),.029,GOLD)
    p.stick((-.127,-1.044,4.064),(.127,-1.044,4.064),.029,GOLD)


def flame(p,at,size,color,v):
    fire = Part('Flicker',p,at,finish='Light')
    fire.turn((0,0,0),[(0,.136),(.095,.185),(.274,.196,.183,.034,0),(.542,.144,.123,.012,0),
                       (.705,.094,.081,-.041,0),(.867,.045,.032,-.049,0),(1,.007,.006,.014,0)],color,12)
    for f,t in frames(2):
        k = (.874+.112*cos(11*t+v)+.094*sin(17*t-v)+.066*cos(t*24-v))
        fire.key(f,rot=(.057*cos(8*t+v),.154*sin(9*t+v),v+.202*cos(11*t+v)),
                 scale=(size*(1.68-k),size*(1.68-k),size*k))


def candle(p,x,y,z,height=1,detail=False):
    if detail:
        p.turn((x,y,z),[(0,.149),(.011,.178),(.029,.181),(.041,.176),(.048,.152),
                          (.046,.126),(.09,.126),(.096,.117)],GOLD,n=24)
        p.turn((x,y,z),[(.084,.101),(.121,.108),(height-.064,.103),(height-.03,.111),
                          (height,.106),(height+.009,.081),(height-.017,.043)],IVORY,n=20)
        for i in range(5):
            a = 1.2566*i+1.07*x
            drop = (.081+.052*cos(17*x+2*i))*min(1,height)
            p.oval((x+.098*cos(a),y+.098*sin(a),z+height-drop),
                   (.018,.024,drop),IVORY,(0,0,a),n=10)
        p.cylinder((x,y,z+height-.019),.044,.013,'FFD175',n=16)
    else:
        p.cylinder((x,y,z+.04),.181,.078,GOLD,n=12)
        p.cylinder((x,y,z+height/2),.107,height,IVORY,n=14)
    p.cylinder((x,y,z+height),.012,.133,BROWN,0,n=7)
    flame(p,(x,y,z+height+.032),.277,'FF8A15',x*4+y)


def bonfire(p, detail=False):
    if detail:
        from kindling import hearth
        hearth(p)
    for i in range(9):
        a = i*tau/9
        if not detail:
            p.stick((.938*cos(a),.884*sin(a),.138),(.231*cos(a),.237*sin(a),.685),.108,WOOD)
            p.oval((.947*cos(a),.896*sin(a),.149),.089,'B9763B',n=10)
        flame(p,(.376*cos(a),.375*sin(a),.247),1.004+.27*sin(a*3),'FF5906',a)
    flame(p,(0,0,.33),2.514,'FF6506',4.3)
    flame(p,(.07,-.32,.42),1.494,'FFA511',2.52)
    flame(p,(-.104,-.528,.29),.916,'FFD554',3.65)
    if detail:
        from kindling import sparks
        sparks(p)
        return
    for j in range(11):
        spark = Part('Ember',p,finish='Light')
        spark.oval((0,0,0),(.032,.032,.069),GOLD,n=8)
        for f,t in frames(2):
            u = (2*t/tau+j/11)%1
            r = .271+.306*sin(t*4+j)*u
            spark.key(f,at=(r*cos(j)+.381*sin(2*t+j),r*sin(j),.51+u*(2.62+.49*cos(j))),
                      scale=.001 if u < .034 or u > .96 else sin(pi*u))
