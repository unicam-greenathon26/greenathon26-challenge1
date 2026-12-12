"""A clothbound landscape book with a gilt tower medallion and a printed path."""
from math import cos, sin, tau, pi

from model import Part, Y, frames
from paper_fold import opening

INK = '112C47'
CLOTH = '153E64'
GOLD = 'EDB553'
LIGHT = 'FFDE90'
VELLUM = 'FFF2C8'
PALE = 'ECCA85'
RUST = 'BA4A33'
HEIGHT = .185
WIDTH = 2.806
DEPTH = 1.277


def star(p, x, y, z, size, colour, dx=1):
    """Four compass rays cut from one piece of foil."""
    for side in (-1,1):
        for end in (-1,1):
            p.add([(0,0,0),(side*dx*size,0,0),(.226*dx*size*side,.226*size*end,0),
                   (0,size*end,0)],[(0,1,2,3)],colour,(x,y,z))


def border(p, side, z, w, a, b, ink, radius=.003):
    for x in (-w,w):
        p.stick((x,side*a,z),(x,side*b,z),radius,ink,n=8)
    for y in (a,b):
        p.stick((-w,side*y,z),(w,side*y,z),radius,ink,n=8)


def medallion(cover):
    """Three towers and a rising star, embossed on the outside of the lid."""
    leaf = Part('Cover foil',cover,(0,0,-HEIGHT),finish='Gilding')
    border(leaf,1,-.002,1.311,.116,1.184,GOLD,.0065)
    border(leaf,1,-.002,1.271,.155,1.145,LIGHT,.0026)
    for side in (-1,1):
        for y in (.16,1.14):
            star(leaf,1.268*side,y,-.007,.086,LIGHT)
            for i in range(3):
                leaf.oval((side*(1.105-i*.051),y,-.005),.009,GOLD,n=8)
        for i in range(4):
            leaf.stick((side*(.565+i*.146),.65,-.004),(side*(.66+i*.146),.65,-.004),.0037,LIGHT)
        for i in range(3):
            star(leaf,side*(.646+i*.167),.65+(.152+i*.065)*(-1 if i%2 else 1),-.006,
                 .067-.013*i,GOLD)
    for radius, stroke in [(.427,.007),(.394,.003)]:
        leaf.line([(radius*cos(i*tau/80),.65+radius*sin(i*tau/80),-.005) for i in range(81)],
                  stroke,LIGHT)
    for j in range(32):
        angle = tau*j/32
        a,b = .45,.489 if j%4 else .542
        leaf.stick((a*cos(angle),.65+a*sin(angle),-.004),
                   (b*cos(angle),.65+b*sin(angle),-.004),.005,GOLD)
    for i in (-1,0,1):
        x,h = .169*i, .314-.074*abs(i)
        leaf.box((x,.837-h/2,-.006),(.111,h,.009),GOLD,.002)
        leaf.box((x,.827-h,-.008),(.148,.047,.012),LIGHT,.003)
        for j in (-1,0,1):
            leaf.box((x+j*.054,.794-h,-.009),(.036,.054,.013),LIGHT,.002)
        cover.box((x,.879-h,-HEIGHT-.012),(.041,.06,.008),INK,0)
    leaf.line([(-.251+i*.0251,.861+.018*cos(tau*i/20),-.006) for i in range(21)],.011,LIGHT)
    star(leaf,0,.371,-.011,.062,LIGHT)


def stack(origin, side):
    block = Part('Front board' if side>0 else 'Back board',origin,finish='Bookcloth')
    y = side*(DEPTH/2+.011)
    block.box((0,y,-.154),(WIDTH,DEPTH-.022,.062),CLOTH,.02,seg=4)
    block.box((0,y,-.121),(WIDTH-.022,DEPTH-.039,.017),INK,.008)
    trim = Part('Gilt edges',block,finish='Gilding')
    trim.box((0,y,-.107),(WIDTH-.089,DEPTH-.08,.018),GOLD,.007)
    sheets = Part('Page block',block,finish='Paper')
    for j in range(9):
        col = (PALE,'F4D999','FBEABF')[j%3]
        sheets.box((0,side*(.631+.001*cos(7*j)),-.096+j*.00845),
                   (2.667+.006*sin(9*j),1.189+.003*cos(7*j),.0086),col,.0014,seg=1)
    sheets.box((0,side*.627,-.026),(2.681,1.21,.009),VELLUM,.003)
    border(trim,side,-.021,1.274,.077,1.163,'C49443',.0035)
    border(trim,side,-.021,1.249,.097,1.138,PALE,.0018)
    for x in (-1.254,1.254):
        star(trim,x,side*1.14,-.018,.059,GOLD)
    if side>0:
        medallion(block)
        for f,_ in frames(1):
            block.key(f,rot=(opening(f),0,0))
    return block


STOPS = (-.99,-.452,.241,.694,1.063)


def line_y(x):
    return -.851+.122*sin(5*x+1.452)+.051*cos(8*x)


def route(page):
    """A red stitched trail crosses the near leaf, from tree to tower."""
    path = Part('Route ink',page,finish='Paper')
    for j in range(48):
        points = []
        for t in (j,j+.62):
            x = -1.12+t*.046
            y = line_y(x)
            points.append((x,y,-.021))
        path.stick(*points,.0051,RUST,n=7)
    for x in STOPS:
        y = line_y(x)
        path.cylinder((x,y,-.019),.048,.003,RUST,n=20)
        star(path,x,y,-.016,.031,VELLUM)
    for j in range(3):
        for s in (-1,1):
            path.stick((s*.22,-1.03-j*.028,-.02),(s*(.451+.095*j),-1.03-j*.028,-.02),
                       .003,PALE,n=6)
    star(path,0,-1.062,-.017,.064,'AA7527',1.68)


def binding(desk):
    hinge = Part('Sewn gutter',desk,(0,0,HEIGHT),finish='Bookcloth')
    hinge.cylinder((0,0,-.013),.018,2.669,INK,.002,Y)
    for side in (-1,1):
        for j in range(3):
            hinge.cylinder((side*(1.193-j*.154),0,-.013),.022,.076,GOLD,.004,Y)
    near = stack(hinge,-1)
    far = stack(hinge,1)
    route(near)
    return hinge,far
