"""Lightweight animated festival ensembles to place along the OSM route.

Everyone faces the audience on the negative Y side. The browser instances
the geometry for each joint while the Blender action controls the performance.
"""
from math import sin, cos, tau, pi
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))

from model import Part, frames, linear, reset
from percussion import between_hits, stroke
from actors import IVORY, GOLD, DARK, RED, BLUE, GREEN, SKIN, HAIR, INK, BROWN, BLUSH
from studio import save, export

PAIRS = ((RED, IVORY), (GREEN, DARK), (BLUE, IVORY))


def face(p, look, cloth, edge, style, phase=0):
    skin, hair = SKIN[look], HAIR[look]
    p.oval((0,0,0),(.342,.312,.324),skin,n=16)
    p.oval((0,.086,.093),(.361,.287,.322),hair,n=14)
    eyes = Part('Gaze',p,(0,-.294,.014))
    for side in (-1,1):
        p.oval((side*.337,-.01,-.015),(.063,.074,.081),skin,n=8)
        p.oval((side*.302,-.063,.092),(.064,.102,.136),hair,n=8)
        p.oval((side*.214,-.237,-.064),(.057,.013,.024),BLUSH[look],(0,0,side*.591),n=8)
        eyes.oval((side*.122,.007,0),(.039,.032,.054),INK,n=9)
        eyes.oval((side*.12-.009,-.024,.018),.011,IVORY,n=6)
        p.oval((side*.124,-.266,.109),(.059,.021,.017),hair,(0,.184*side,.384*side),n=8)
    p.oval((0,-.311,-.028),(.033,.032,.027),skin,n=7)
    p.line([(-.069,-.287,-.088),(-.045,-.295,-.109),(0,-.296,-.123),
            (.045,-.295,-.109),(.069,-.287,-.088)],.011,INK,6)
    if style == 'court':
        p.oval((0,.161,.223),(.379,.309,.256),cloth,n=13)
        p.oval((0,.298,.117),(.38,.266,.364),hair,n=14)
        p.oval((0,.209,.411),(.228,.216,.144),hair,n=10)
        for j in range(13):
            a = pi*j/12
            p.oval((.347*cos(a),-.104,.108+.287*sin(a)),.044,GOLD,n=7)
        for sign in (-1,1):
            for j in range(5):
                p.oval((sign*.323,.13,.119-j*.112),(.083,.142,.118),hair,n=8)
    else:
        p.turn((0,0,0),[(.168,.348,.33),(.277,.406,.369),(.378,.36,.33,.041,0),
                          (.448,.186,.166,.086,0)],cloth,16)
        p.cylinder((0,0,.195),.362,.063,edge,0,n=16)
        p.oval((.091,0,.437),.056,GOLD,n=7)
        if style == 'drums' or look == 0:
            p.oval((.333,-.13,.416),(.059,.038,.236),IVORY,(0,.56,0),n=9)
            p.oval((.289,-.216,.267),.072,GOLD,n=8)
        else:
            p.oval((0,-.347,.241),.061,GOLD,n=8)
    for f,t in frames(2):
        eyes.key(f,scale=(1,1,1-.94*max(0,cos(2*t+1.23*look+phase))**58))


def drum(p, tone):
    x,y,z = 0,-.398,.794
    p.cylinder((x,y,z),.294,.356,tone,.011,n=16)
    p.cylinder((x,y,z+.178),.295,.036,IVORY,.01,n=16)
    for side in (-1,1):
        p.cylinder((x,y,z+.156*side),.31,.048,GOLD,.011,n=16)
        p.stick((side*.192,-.138,1.187),(side*.207,-.331,.919),.023,BROWN,6)
    for i in range(12):
        a,b = tau*i/12,tau*(i+1)/12
        z1 = .156*(-1)**i
        p.stick((.296*cos(a),y+.296*sin(a),z+z1),
                (.296*cos(b),y+.296*sin(b),z-z1),.012,IVORY,5)


def guest(name, x, cloth, trim, look, style='wave', phase=0, follow=None, beats=()):
    p = Part(name, at=(x,0,0))
    skin = SKIN[look]
    for side in (-1,1):
        p.cylinder((side*.127,0,.362),.097,.503,DARK,0,n=9)
        p.oval((side*.127,-.056,.081),(.106,.173,.086),BROWN,n=9)
        p.cylinder((side*.127,0,.219),.108,.264,BROWN,.012,n=10)
        p.cylinder((side*.127,0,.31),.114,.042,'AD5933',0,n=10)
    bottom = .072 if style == 'court' else .532
    radius = .451 if style == 'court' else .332
    p.turn((0,0,0),[(bottom+.041,radius,.81*radius),(.852,.26,.192),
                     (1.055,.292,.201),(1.124,.197,.143)],cloth,20,pleat=.035)
    p.turn((0,0,0),[(bottom,radius+.013,.815*radius),
                     (bottom+.061,radius,.81*radius)],trim,20,pleat=.035)
    p.turn((0,0,0),[(.707,.31,.237),(.793,.298,.227)],BROWN,16)
    p.box((0,-.232,.75),(.127,.045,.099),GOLD,.013,seg=1)
    p.turn((0,0,1.101),[(-.052,.308,.248),(.016,.253,.227),(.085,.18,.153)],IVORY,20,pleat=.082)
    for j in (0,1):
        p.oval((0,-.207,.887+j*.106),.023,GOLD,n=6)
    head = Part('Face',p,(0,0,1.39))
    face(head,look,cloth,trim,style,phase)
    if style == 'drums':
        drum(p, cloth)
    for side in (-1,1):
        a = Part('Sleeve',p,(.278*side,0,1.012))
        a.oval((0,0,-.081),(.114,.129,.19),cloth,n=10)
        a.cylinder((0,0,-.179),.104,.057,trim,0,n=10)
        a.cylinder((0,0,-.236),.079,.106,cloth,0,n=10)
        hand = Part('Hand',a,(0,0,-.263))
        hand.cylinder((0,0,-.091),.079,.218,cloth,.016,n=10)
        hand.cylinder((0,0,-.184),.086,.041,IVORY,0,n=10)
        hand.oval((0,0,-.252),(.093,.085,.101),skin,n=9)
        hand.oval((-side*.063,-.059,-.236),.045,skin,n=7)
        if style == 'drums':
            tip = (-side*.177,-.057,-.483)
            hand.stick((.092*side,.021,-.207),tip,.019,BROWN,7)
            hand.oval(tip,.036,GOLD,n=8)
        cues = beats[int(side>0)::2] if style=='drums' else ()
        for f,t in frames(1 if cues else 2):
            wave = .5+.5*cos(t*2+.938*look+phase)
            if cues:
                position = between_hits(f,cues)
                a.key(f,rot=(-.583-.246*stroke(position,False),-side*.113,0))
                hand.key(f,rot=(-1.418-.389*stroke(position,True),0,0))
            elif style == 'drums':
                # At the low pose the 36 mm tip just touches the drumhead
                # at z=.990. At full lift it stays in front of the face.
                lift = .5+.5*side*cos(6*t)
                a.key(f,rot=(-.583-.246*lift,-side*.113,0))
                hand.key(f,rot=(-1.42-.389*lift,0,0))
            elif style == 'wave' and ((look%2 and side<0) or (not look%2 and side>0)):
                a.key(f,rot=(-.14,-side*(.446+.956*wave),-.113*side))
                hand.key(f,rot=(-.13,-side*(.859+.33*wave+.472*wave*cos(t*11)),0))
            else:
                a.key(f,rot=(-.124-.092*wave,-side*.328,0))
                hand.key(f,rot=(-.672-.198*wave,side*.141,0))
        if cues:
            linear([a,hand])
    for f,t in frames(3):
        pan = follow(f) if follow else .312*sin(t+look*1.63)
        head.key(f,rot=(-.141+.067*cos(t*4+look+phase),.068*sin(t*2+look+phase),pan))
    return p


def standard(code, x, pair, phase):
    """Split district colours on a pleated banner with a swinging lower edge."""
    p = Part(code,at=(x,1.42,0))
    p.turn((0,0,0),[(0,.292),(.086,.308),(.163,.237),(.21,.167),
           (.473,.109),(.481,.068),(3.935,.053)],BROWN,12)
    for h in (.298,3.456,3.885):
        p.cylinder((0,0,h),.092 if h>2 else .163,.094,GOLD,.012,n=12)
    p.oval((0,0,3.979),(.116,.116,.148),GOLD,n=12)
    p.stick((-.844,-.073,3.714),(.844,-.073,3.714),.046,BROWN,10)
    for side in (-1,1):
        p.oval((.824*side,-.07,3.714),.086,GOLD,n=9)
    cloth = Part('Standard',p,(0,-.116,3.71))
    for j in range(24):
        x1 = -.723+1.446*j/24
        x2 = -.723+1.446*(j+1)/24
        z1,z2 = -1.997+.687*abs(x1),-1.997+.687*abs(x2)
        # Each panel has its own normals across the crease.
        y2 = -.064+.062*cos(4*tau*(j+1)/24)
        y1 = -.064+.062*cos(4*tau*j/24)
        a,b,c,d = (x1,y1,0),(x2,y2,0),(x2,y2,z2),(x1,y1,z1)
        tone = pair[j//12] if j not in (0,23) else GOLD
        cloth.add([a,b,c,d],[(0,3,2,1)],tone)
        cloth.add([(u,v+.008,w) for u,v,w in [a,b,c,d]],[(0,1,2,3)],tone)
        cloth.stick(d,c,.025,GOLD,6)
    for j in range(4):
        cloth.oval((0,-.107,-2.015-j*.056),.053-j*.007,GOLD,n=8)
    for side in (-1,1):
        for j in range(2):
            cloth.stick((.29*side,-.067,-.531-j*.611),(.401*side,-.076,-.531-j*.611),.022,GOLD,6)
    for f,t in frames(4):
        cloth.key(f,rot=(-.142+.109*cos(4*t+phase)+.029*cos(9*t+phase),.025*sin(2*t+phase),0))
    return p


if __name__ == '__main__':
    scene = reset(6)
    guest('Rosa',-3,RED,IVORY,0)
    guest('Teo',-1.5,GREEN,DARK,1)
    guest('Lia',0,BLUE,IVORY,2)
    guest('Tamburo',1.5,RED,IVORY,3,'drums')
    guest('Corte',3,'702D5D',GOLD,2,'court')
    for i,name in enumerate(('Sossanta','DiMezzo','Muralto')):
        standard(name,(i-1)*2.46,PAIRS[i],i*2.08)
    export(scene,'festa',HERE.parents[1]/'frontend/public/game/assets/stage',10)
    save(scene,'festa',HERE/'renders',width=9.7,focus=1.87,preview='--preview' in sys.argv)
