"""Handmade torrone and egg pasta for two original festival windows."""
from math import sin, cos, pi
from model import X
from shopfront import BRASS, MILK, INK, WOOD, PALE

CREMA = 'FFE0A1'
NOCCIOLA = 'AA5322'


def jar(p, x, z, colour, height=.385):
    profile = [(0,.111),(.062,.135),(.646,.135),(.776,.1),(.89,.1)]
    p.turn((x,-.593,z),[(h*height,r) for h,r in profile],colour,12)
    p.cylinder((x,-.593,z+.913*height),.123,height*.174,BRASS,.008,n=12)
    p.cylinder((x,-.593,z+.424*height),.138,height*.349,MILK,0,n=12)
    p.oval((x,-.725,z+.424*height),(.043,.014,.052),colour,n=7)


def torrone(p, sign):
    # Honey pots, ribboned gift boxes and slabs with visible almonds.
    for j in range(5):
        jar(p,(j-2)*.345,1.76,('B33D23','DC7022','F39F26')[j%3],.411-.039*(j%2))
    for j in range(3):
        x = (j-1)*.579
        for k in range(2+j%2):
            z = 1.272+.132*k
            p.box((x,-.627,z),(.531,.34,.124),('B73623','228180','FCA446')[(j+k)%3],.006,seg=1)
            p.box((x+.079,-.627,z),(.062,.355,.129),MILK,0)
            p.box((x-.158,-.801,z),(.101,.014,.048),BRASS,0)
    for group in range(3):
        x = (group-1)*.568
        for j in range(3):
            z = .723+j*.133
            p.box((x,-.609,z),(.515,.338,.128),MILK if group!=1 else CREMA,.014,seg=1)
            for i in range(6):
                a = i*1.52+j
                p.oval((x+(i-2.5)*.081,-.777,z+.016*cos(a)),(.034,.009,.023),
                       NOCCIOLA if i%2 else 'D18542',(0,sin(a),0),n=6)
    # The swinging sign is visible on both approaches.
    for direction in [-1,1]:
        x = direction*.073
        for s in [-1,1]:
            sign.oval((x,s*.071,-.359),(.034,.054,.107),MILK,(s*.64,0,0),n=9)
        sign.oval((x,0,-.483),(.043,.143,.082),'FFD060',n=10)
        for k in [-1,1]:
            sign.oval((x+.032*direction,.044*k,-.483),(.019,.017,.081),INK,n=8)


def pasta(p, sign):
    # Bronze-coloured pasta dies and a row of pantry jars.
    for i,colour in enumerate(('307353','D74124','FEB229','C22D14','6B912D')):
        jar(p,(i-2)*.34,1.76,colour,.405-.031*(i%3))
    # Ribbons of egg pasta draped over the rail.
    p.stick((-.902,-.582,1.607),(.902,-.582,1.607),.031,WOOD,n=8)
    for j in range(24):
        x = (j-11.5)*.068
        base = 1.25+.031*sin(j*4.29)
        p.line([(x,-.52,base+.094),(x,-.525,1.559),
                (x,-.552,1.635),(x,-.6,1.646),(x,-.64,1.59),
                (x+.014*cos(4*j),-.662,1.36),(x+.018*sin(j),-.655,base)],
               .028,('FFCF56','FFDC73','EBAB35')[j%3],n=5)
    for j in range(5):
        x = (j-2)*.344
        height = 2+j%2
        for k in range(height):
            points = []
            for i in range(27):
                a = i*pi/6
                r = .083+.041*i/26
                points.append((x+r*cos(a),-.604+r*sin(a),.699+.122*k+.003*i))
            p.line(points,.031,'FFCE58' if k%2 else 'FFD765',n=5)
    for direction in [-1,1]:
        x = direction*.071
        sign.stick((x,0,-.628),(x,0,-.293),.018,PALE,n=6)
        for i in range(3):
            for s in [-1,1]:
                sign.oval((x,s*.044,-.543+.087*i),(.026,.034,.077),
                          MILK,(-.704*s,0,0),n=8)
        sign.oval((x,0,-.276),(.029,.031,.067),MILK,n=8)
