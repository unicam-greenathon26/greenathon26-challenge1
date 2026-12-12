"""Layers of cut paper on the inside of the turning cover."""
from math import cos, sin, tau
from random import Random

from binding import star, INK, LIGHT, PALE, VELLUM, GOLD
from model import Part


def groves(page):
    """Three small woodcuts beside the red route, printed flat to the leaf."""
    trees = Part('Cypress woodcuts',page,finish='Paper')
    for origin,y in [(-.641,-.707),(-.012,-.971),(.74,-.721)]:
        for i in range(-1,2):
            x = origin+i*.077
            height = .176-.051*abs(i)
            col = ('639274','376E5B','BFA960')[i+1]
            trees.add([(x,y,0),(x+.032,y+height*.41,0),(x+.011,y+height*.888,0),
                       (x,y+height,0),(x-.021,y+height*.716,0),(x-.033,y+height*.31,0)],
                      [(0,1,2,3,4,5)],col,(0,0,-.02113))
            trees.add([(x-.005,y-.011,0),(x+.005,y-.011,0),(x,y+height*.7,0)],
                      [(0,1,2)],INK,(0,0,-.02076))
        for j in range(2):
            trees.box((origin,y-.013-j*.017,-.02112),(.312-.086*j,.005,.00049),PALE,0)


def sky(page):
    ink = Part('Night print',page,finish='Paper')
    foil = Part('Constellations',page,finish='Gilding')
    width = 1.197
    ink.box((0,.628,-.0205),(2*width,.916,.0016),INK,.0004)
    for i,c in enumerate(('24456C','315980','3B7590')):
        y = .932-i*.177
        ink.box((0,(y+.17)/2,-.01952+i*.00031),(width*2,y-.17,.00033),c,0)
    # A crescent punched from a circle of gold paper.
    u,v = -.767,.784
    foil.cylinder((u,v,-.018),.191,.00091,LIGHT,0,n=96)
    ink.cylinder((u+.067,v+.047,-.0172),.148,.00091,'24456C',0,n=96)
    rng = Random(839)
    for i in range(72):
        x,y = rng.uniform(-1.156,1.156),rng.uniform(.544,1.044)
        if (x-u)**2+(y-v)**2<.235**2:
            continue
        if i%7 == 0:
            star(foil,x,y,-.0179,rng.uniform(.016,.043),LIGHT)
        else:
            ink.cylinder((x,y,-.0182),rng.uniform(.0026,.0072),.00046,VELLUM,0,n=8)
    glints = [(-.29,.781),(-.057,.822),(.106,.691),(.264,.922),(.463,.794),
              (.391,.616),(.106,.691)]
    foil.line([(x,y,-.0172) for x,y in glints],.0018,PALE,n=6)
    for i,(x,y) in enumerate(glints[:-1]):
        star(foil,x,y,-.015,.026+.02*(i%2),LIGHT)
        ink.cylinder((x,y,-.01484),.011,.00036,VELLUM,0,n=14)
    # Overlapping silhouettes descend to the paper joints on the lower border.
    for layer,col in enumerate(('28657A','1A565E','123D4C')):
        ridge = []
        for j in range(65):
            x = -width+width*j/32
            h = .487-.099*layer+.084*cos(5.96*x+layer*2.39)+.029*cos(15*x+layer*2.239)
            ridge.extend([(x,.17,0),(x,h,0)])
        ink.add(ridge,[(k,k+2,k+3,k+1) for k in range(0,128,2)],col,
                (0,0,-.016+layer*.0008))
    # A few cypresses cast long slivers of ink against the sky.
    for x,h in [(-1.081,.628),(-1.009,.522),(.936,.567),(.999,.644),
                (1.123,.737),(.016,.518),(-.071,.473)]:
        ink.add([(x,.221,0),(x+.037,h-.126,0),(x,h,0),(x-.037,h-.126,0)],
                [(0,1,2,3)],'123D4C',(0,0,-.0141))
    for j in range(61):
        x = rng.uniform(-1.177,1.177)
        ink.box((x,rng.uniform(.198,.352),-.01381),(.016,.009,.00025),
                rng.choice((LIGHT,'F18355',GOLD)),0)
