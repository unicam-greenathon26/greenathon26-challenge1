"""Concertina cards for the imaginary miniature of Camerino inside Pip's book."""
from math import cos, sin, tau, pi

from model import Part, X, frames
from paper_fold import Fold, opening
from binding import INK, GOLD, LIGHT, VELLUM, PALE, RUST


def card(pages, name, x, a, c, strips):
    """Fold a rigid cut-out on the near leaf using stays on the moving cover."""
    hinge,far = pages
    folded = Fold(a,c)
    panel = Part(name,hinge,(x,-a,0),finish='Paper')
    glue = Part('Pasted joints',hinge,finish='Paper')
    seams = Part('Hinged tabs',far,finish='Paper')
    for offset in strips:
        tab = x+offset
        glue.box((tab,-a+.028,-.019),(.082,.069,.005),PALE,.001)
        glue.box((tab,-a+.002,-.009),(.079,.005,.021),VELLUM,.0006)
        seams.box((tab,folded.b+.028,-.019),(.074,.061,.005),PALE,.001)
        seams.box((tab,folded.b+.001,-.014),(.07,.004,.008),VELLUM,.0006)
        panel.box((offset,.007,c+.015),(.068,.006,.034),PALE,.001)
        stay = Part('Paper hinge',hinge,finish='Paper')
        stay.box((0,folded.length/2,0),(.066,folded.length,.004),'E6BF83',.001)
        for f,_ in frames(1):
            lean,(y,z),pitch = folded.pose(opening(f))
            stay.key(f,at=(tab,y,z),rot=(pitch,0,0))
    for f,_ in frames(1):
        panel.key(f,rot=(folded.pose(opening(f))[0],0,0))
    return panel


CORAL = 'DE7651'
CREAM = 'FFD99F'
TEAL = '16746D'
COPPER = '408989'


def trim(p,x,z,w,h,colour=VELLUM,depth=.008):
    p.box((x,-depth,z),(w,.004,h),colour,.00075,seg=1)


def arc(p,x,z,r,top,colour):
    """The space under the crown of the arch is open all the way through."""
    edge = [(x-r*cos(i*pi/20), z+r*sin(i*pi/20)) for i in range(21)]
    p.cut(edge+[(x+r,top),(x-r,top)],0,.009,colour)
    p.line([(u,-.006,v) for u,v in edge],.0051,CREAM)
    trim(p,x,z+r+.005,.022,.017,VELLUM,.011)


def facade(p):
    lights = Part('Piazza windows',p,finish='Lamplight')
    p.box((0,0,.323),(1.128,.01,.208),CORAL,.001)
    for i in range(-2,3):
        x = i*.222
        arc(p,x,.131,.086,.22,CORAL)
        for side in (-1,1):
            trim(p,x+.086*side,.076,.008,.113,CREAM,.006)
        trim(p,x,.32,.128,.145,CREAM,.006)
        trim(p,x,.32,.101,.121,INK,.0087)
        trim(lights,x,.32,.082,.101,'FFAB3F',.0108)
        trim(p,x,.32,.009,.108,RUST,.013)
        trim(p,x,.334,.085,.011,RUST,.013)
        for z in (.25,.392):
            trim(p,x,z,.15,.016,VELLUM,.012)
        for k in range(-2,3):
            trim(p,x+k*.024,.264,.006,.034,VELLUM,.015)
        trim(p,x,.283,.121,.009,VELLUM,.016)
    for j in range(6):
        x = (j-2.5)*.222
        p.box((x,0,.112),(.05,.009,.221),CORAL,.001)
        trim(p,x,.207,.026,.389,CREAM,.009)
        for h in (.014,.131,.399):
            trim(p,x,h,.051,.023,VELLUM,.012)
    for h,w,c in [(.008,1.194,PALE),(.222,1.166,VELLUM),(.412,1.213,CREAM),(.433,1.189,RUST)]:
        trim(p,0,h,w,.02,c,.011)
    # The apex overlaps the clocks' lower cornice. The cross and roundel
    # are foil on the uppermost sheet, with the cornice just underneath.
    for y,z,w,h,c in [(.005,.408,.378,.155,CREAM),(.008,.431,.287,.103,RUST)]:
        p.cut([(-w,z),(w,z),(0,z+h)],-y,.004,c)
    trim(p,0,.416,.751,.022,VELLUM,.014)
    for side in (-1,1):
        p.stick((side*.377,-.013,.418),(0,-.013,.562),.005,VELLUM)
    foil = Part('Pediment',p,finish='Gilding')
    foil.cylinder((0,-.012,.471),.038,.004,GOLD,.001,X,32)
    p.cylinder((0,-.015,.471),.025,.003,INK,.001,X,28)
    foil.stick((0,-.004,.552),(0,-.004,.643),.005,LIGHT)
    foil.stick((-.024,-.004,.607),(.024,-.004,.607),.005,LIGHT)
