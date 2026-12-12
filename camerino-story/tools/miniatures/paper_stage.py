"""A twilight writing desk with a stitched ribbon, reading lamp and valley lights."""
from math import cos, sin, tau, pi
from random import Random

from binding import INK, CLOTH, GOLD, LIGHT, VELLUM
from model import Part, X, Y, frames


def ribbon(desk):
    """Trace the scarlet silk over the board, curling onto the tabletop."""
    p = Part('Bookmark',desk,(.632,0,0),finish='Silk')
    path = [(1.175,.119),(1.254,.119),(1.303,.113),(1.328,.097),
            (1.349,.077),(1.382,.041),(1.412,.022),(1.452,.012),
            (1.5,.008),(1.535,.008),(1.57,.013),(1.605,.021),
            (1.635,.02),(1.672,.013),(1.713,.008),(1.74,.008)]
    width = .087

    def silk(i,u):
        y,z = path[i]
        x = .19*(y-1.23)+u*width
        v = (1-abs(u))*max(0,(i-11)/4)*.073
        return (x,-y+v,z+.0034*cos(2*pi*u+.53*i))

    points = [silk(i,(j-6)/6) for i in range(len(path)) for j in range(13)]
    faces = []
    for i in range(len(path)-1):
        for j in range(12):
            k = i*13+j
            faces.append((k,k+13,k+14,k+1))
    p.add(points,faces,'C8271D')
    for s in (-1,1):
        p.line([silk(i,s*.884) for i in range(len(path))],.0029,LIGHT)
    for i in (12,13):
        p.line([silk(i,(j-6)/6) for j in range(13)],.0024,GOLD)


def table(scale):
    desk = Part('Walnut desk',scale=scale,finish='Walnut')
    for j in range(-4,5):
        color = ('64392A','80402A','76402F','693627')[j%4]
        desk.box((0,j*.776,-.099),(17,.775,.198),color,.009,seg=3)
    ribbon(desk)
    return desk


LAMP = (-2.016,.711,0)


def lantern(desk):
    frame = Part('Reading lamp',desk,LAMP,(0,0,-.213),finish='Enamel')
    gilt = Part('Filigree',frame,finish='Gilding')
    bronze = '774A27'
    patina = '1C5E5D'
    frame.turn((0,0,0),[(0,.314),(.032,.341),(.074,.332),(.086,.311),
                        (.124,.292),(.143,.311),(.165,.291)],INK,48)
    for h,r in ((.04,.344),(.121,.304),(.149,.315),(.933,.369),(1.127,.211)):
        gilt.cylinder((0,0,h),r,.019,GOLD,.004,n=48)
    for j in range(6):
        a,b = tau*j/6,tau*(j+1)/6
        x,y = .286*sin(a),.286*cos(a)
        frame.cylinder((x,y,.54),.019,.771,CLOTH,.006,n=12)
        for h in (.18,.874):
            gilt.cylinder((x,y,h),.027,.058,GOLD,.004,n=12)
        edge = []
        for i in range(19):
            u = .5-.493*cos(i*pi/18)
            edge.append((x*(1-u)+.286*sin(b)*u,y*(1-u)+.286*cos(b)*u,
                         .734+.132*sin(i*pi/18)))
        gilt.line(edge,.0088,GOLD)
    frame.turn((0,0,0),[(.891,.298),(.913,.376),(.945,.372),(1.046,.241),
                        (1.072,.22),(1.102,.209),(1.14,.186),(1.176,.214),
                        (1.199,.186),(1.233,.098),(1.25,.04)],patina,36)
    for j in range(12):
        a = tau*j/12
        gilt.stick((.366*sin(a),.366*cos(a),.946),(.213*sin(a),.213*cos(a),1.079),
                   .0057,GOLD)
        frame.oval((.211*sin(a),.211*cos(a),1.093),(.024,.009,.023),
                   INK,(0,0,-a),n=10)
    gilt.oval((0,0,1.255),(.051,.051,.035),bronze,n=18)
    gilt.line([(.131*sin(i*tau/42),0,1.417-.139*cos(i*tau/42)) for i in range(43)],
              .014,GOLD)
    wax = Part('Beeswax',frame,finish='Wax')
    wax.cylinder((0,0,.319),.144,.332,'FFE4B5',.022,n=36)
    wax.turn((0,0,.467),[(-.013,.145),(.016,.143),(.032,.136),
                         (.023,.112),(.015,.096)],VELLUM,34)
    for i in range(9):
        a = i*tau/9
        wax.oval((.133*cos(a),.133*sin(a),.451),(.02,.021,.054+.036*cos(a*7)),
                 VELLUM,n=12)
    frame.stick((0,0,.48),(0,0,.562),.008,bronze)
    fire = Part('Candle',frame,(0,0,.532),finish='Glow')
    fire.turn((0,0,0),[(-.015,.009),(.025,.047),(.067,.039),(.12,.022),
                       (.148,.012),(.181,.001)],'FFA743',24)
    for f,t in frames(2):
        fire.key(f,rot=(.057*cos(17*t),.105*sin(6*t)+.059*cos(21*t),0),
                 scale=(1,1,1+.132*sin(17*t)+.087*cos(11*t)))


def rooftops(desk):
    """Warm pinpricks of light among the blue silhouettes beyond the desk."""
    rng = Random(534)
    sky = Part('Twilight',desk,finish='Twilight')
    sky.box((0,21,0),(60,.04,24),'204D67',0)
    for row in range(3):
        mass = Part('Hillside',desk,finish='Haze')
        windows = Part('Distant glow',desk,finish='Distant')
        x = -17
        while x < 15:
            w = rng.uniform(.68,1.48)
            y = rng.uniform(5,6)+row*3.1
            crest = .36*sin(x*1.638+row*3)+.29*cos(x*.819+row*2)
            ridge = rng.uniform(-.761,.234)+.461*row+crest
            eave = ridge-rng.uniform(.09,.31)
            walls = ('0D263B','123147','194059')[row]
            mass.cut([(x,-7),(x+w,-7),(x+w,eave),(x+w/2,ridge),(x,eave)],y,.51,walls)
            if rng.random()<.2:
                mass.cylinder((x,y-.396,eave-2.67),.038,4.617,'0A2130',0,n=9)
                mass.oval((x,y-.4,eave-.193),(.164,.168,.947),'0A2130')
            # A chimney breaks the reduction to simple roof silhouettes.
            if int(x*7)%3==0:
                mass.box((x+.167,y,ridge-.123),(.136,.17,.682),walls,.005)
                mass.box((x+.167,y,ridge+.19),(.188,.206,.064),walls,.003)
            for j in range(3):
                for i in range(2):
                    if rng.random()>.234:
                        continue
                    u,v = x+(i+1)*w/3, eave-.247-.442*j
                    tone = rng.choice(('FF9C32','FF8138','FFDD8B','FFAF58','82DEFF'))
                    windows.oval((u,y-.269,v),(.027,.023,rng.uniform(.032,.051)),tone,n=10)
            x += w+.003
