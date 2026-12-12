"""Concertina cards for the imaginary miniature of Camerino inside Pip's book."""
from math import cos, sin, tau, pi

from model import Part, X, Y, frames
from paper_fold import Fold, opening
from binding import INK, GOLD, LIGHT, VELLUM, PALE, RUST


def card(pages, name, x, a, c, strips, width):
    """Fold a rigid cut-out on the near leaf using stays on the moving cover."""
    hinge,far = pages
    folded = Fold(a,c)
    panel = Part(name,hinge,(x,-a,0),finish='Paper')
    glue = Part('Pasted joints',hinge,finish='Paper')
    seams = Part('Hinged tabs',far,finish='Paper')
    # A long folded foot supports the full cut edge rather than a pair of
    # isolated dots. The shallow front lip clears the trim in the flat pose.
    glue.box((x,-a+.024,-.019),(width,.056,.005),PALE,.001)
    glue.box((x,-a+.002,-.009),(width,.005,.021),VELLUM,.0006)
    if width>1:
        glue.box((x,-a-.04,-.019),(width+.018,.081,.005),'DDA865',.001)
        glue.box((x,-a-.017,-.0155),(width+.009,.039,.003),VELLUM,.0007)
    for offset in strips:
        tab = x+offset
        seams.box((tab,folded.b+.028,-.019),(.074,.061,.005),PALE,.001)
        seams.box((tab,folded.b+.001,-.014),(.07,.004,.008),VELLUM,.0006)
        panel.box((offset,.007,c+.015),(.068,.006,.034),PALE,.001)
        # Rolled paper on the axes keeps the joints touching at steep angles.
        panel.cylinder((offset,folded.t,c),.0025,.068,CREAM,.0004,Y,n=10)
        seams.cylinder((tab,folded.b,-folded.t),.0025,.07,CREAM,.0004,Y,n=10)
        stay = Part('Paper hinge',hinge,finish='Paper')
        stay.box((0,folded.length/2,0),(.066,folded.length,.004),'E6BF83',.001)
        for f,_ in frames(1):
            _,(y,z),pitch = folded.pose(opening(f))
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


def campanile(panel, side):
    p = Part('Paper campanile',panel,(side*.418,0,0),finish='Paper')
    p.box((0,0,.512),(.227,.009,.194),CORAL,.001)
    for s in (-1,1):
        p.box((s*.092,0,.695),(.043,.009,.187),CORAL,.001)
        trim(p,s*.093,.684,.021,.164,CREAM,.006)
        trim(p,s*.097,.512,.018,.14,CREAM,.006)
    arc(p,0,.702,.071,.791,CORAL)
    for z,col,w in [(.592,CREAM,.259),(.611,VELLUM,.244),(.786,CREAM,.241),(.804,RUST,.271)]:
        trim(p,0,z,w,.021,col,.009)
    # Opposite light and dark dials, as on the freestanding model.
    face,hand = (VELLUM,INK) if side<0 else (INK,VELLUM)
    for y,r,tone in [(.006,.078,RUST),(.009,.071,LIGHT),(.012,.061,face)]:
        p.cylinder((0,-y,.515),r,.003,tone,.0007,X,n=44)
    for j in range(12):
        a = j*tau/12
        p.box((.051*sin(a),-.014,.515+.051*cos(a)),(.005,.002,.013 if j%3==0 else .008),
              hand,0,(0,a,0))
    for angle,length in [(-1.097,.033),(1.151,.044)]:
        p.stick((0,-.015,.515),(length*sin(angle),-.015,.515+length*cos(angle)),.003,hand,7)
    p.cylinder((0,-.017,.515),.009,.003,GOLD,.0007,X,14)
    # Two pieces of green card and a thin metallic seam suggest the roof.
    p.cut([(-.128,.801),(.128,.801),(.066,.864),(-.066,.864)],0,.009,TEAL)
    p.cut([(-.065,.857),(.065,.857),(.055,.89),(.022,.916),(0,.93),
           (-.022,.916),(-.055,.89)],0,.009,COPPER)
    for k in (-1,0,1):
        p.stick((k*.085,-.006,.808),(k*.041,-.006,.857),.003,COPPER)
        p.stick((k*.044,-.006,.867),(k*.018,-.006,.912),.003,TEAL)
    trim(p,0,.862,.144,.012,INK,.006)
    foil = Part('Finial',p,finish='Gilding')
    foil.stick((0,-.003,.918),(0,-.003,.958),.0042,GOLD)
    foil.cylinder((0,-.005,.931),.013,.006,LIGHT,.001,X,22)
    chime = Part('Cutwork bell',p,(0,-.003,.748),finish='Gilding')
    p.stick((0,0,.787),(0,0,.742),.004,INK)
    chime.cut([(-.039,-.073),(.039,-.073),(.024,-.054),(.022,-.021),(.017,-.01),
               (0,0),(-.017,-.01),(-.022,-.021),(-.024,-.054)],0,.006,GOLD)
    trim(chime,0,-.074,.089,.009,LIGHT,.003)
    chime.cylinder((0,0,-.078),.012,.006,RUST,.001,X,n=16)
    for f,_ in frames(1):
        # Wait until clear of the near leaf before sounding, then wind down.
        elapsed = max(0,f-80-side*5)
        swing = .292*sin(elapsed*.316)/(1+(elapsed/36)**2)
        chime.key(f,rot=(0,swing,0))


def cathedral(pages):
    panel = card(pages,'Piazza Cavour',-.492,.211,.316,(-.444,.444),1.187)
    facade(panel)
    for s in (-1,1):
        campanile(panel,s)
    return panel


def house(pages, x, a, width, eave, paint):
    p = card(pages,'Town house',x,a,eave*.58,(0,),width)
    half = width/2
    p.box((0,0,eave/2),(width,.009,eave),paint,.001)
    p.cut([(-half,eave-.001),(half,eave-.001),(0,eave+.089)],0,.009,paint)
    trim(p,0,.013,width,.025,RUST,.005)
    trim(p,0,.186,width,.012,CREAM,.005)
    trim(p,0,eave,width,.013,CREAM,.005)
    p.cylinder((0,-.006,eave+.032),.019,.008,RUST,.001,X,20)
    p.box((half*.61,0,eave+.064),(.041,.009,.105),RUST,.0007)
    trim(p,half*.61,eave+.116,.059,.022,CORAL,.002)
    for side in (-1,1):
        p.stick((side*(half+.009),-.007,eave),(0,-.007,eave+.095),.012,RUST,n=9)
    for k in range(7):
        x0 = k*.018-.054
        p.stick((x0,-.007,.013),(x0,-.007,.133),.009,
                ('855135','A25537')[k%2])
    p.cylinder((0,-.006,.124),.059,.008,INK,.001,X,24)
    p.cylinder((0,-.009,.124),.048,.008,'9D4B35',.001,X,24)
    p.cylinder((.026,-.016,.071),.009,.005,LIGHT,.001,X,12)
    light = Part('Windows',p,finish='Lamplight')
    for s in (-1,1):
        u,z = s*.066,(eave+.18)/2
        trim(p,u,z,.083,.101,CREAM,.006)
        trim(p,u,z,.064,.091,INK,.0077)
        trim(light,u,z,.048,.077,'FFC16C',.0097)
        trim(p,u,z,.006,.089,RUST,.013)
        trim(p,u,z+.01,.06,.007,RUST,.013)
        trim(p,u,z-.046,.096,.012,VELLUM,.012)
        for t in (-1,1):
            trim(p,u+.043*t,z,.017,.089,TEAL,.011)
    return p


def cypress(pages,x,a,h):
    p = card(pages,'Folded cypress',x,a,h*.441,(0,),.069)
    trim(p,0,.105,.035,.206,'985135',0)
    for sign,col in ((1,'17856E'),(-1,'085E59')):
        edge = [(0,.106),(.029,.121),(.059,.157),(.07,h*.433),
                (.052,h*.722),(.023,h*.91),(0,h)]
        p.cut([(sign*u,z) for u,z in edge[::sign]],0,.009,col)
        for i in range(5):
            z = .17+i*(h-.17)/6
            p.stick((sign*.012,-.006,z),(sign*.038,-.006,z+.036),.0032,
                    'A9D98B' if sign==1 else '47AD83')
    return p


def town(pages):
    """Use distinct folds for a staggered skyline, with room along X to close."""
    return [cathedral(pages),cypress(pages,-1.205,.327,.521),
            house(pages,.305,.352,.27,.325,'E99856'),
            house(pages,.633,.175,.312,.401,'CA6743'),
            house(pages,.961,.287,.265,.331,'FFC361'),
            cypress(pages,1.203,.239,.558)]
