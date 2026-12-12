"""Modular trim for the streets. A bay is 3.30 m and faces Blender -Y.

The browser aligns instances with the repeat of the existing wall textures.
Use a little relief to catch low sun without intruding into the walking lane.
"""
from math import cos, sin, pi
from model import Part
from scenery import arch

STONE = 'EFCFA9'
EDGE = 'FFEDCD'
SHADE = 'B38870'
IRON = '323644'
HONEY = 'F8B849'
GLASS = '53777F'
FRAME = '382B30'


def opening(p, entrance):
    """Cut-stone voussoirs surround the lintel and half-round fanlight."""
    r, spring = (.94, 2.01) if entrance else (.67, 2.13)
    stone = (.19 if entrance else .15)
    foot = .02 if entrance else .18
    crown = spring+r
    arch(p, 0, -.017, foot, (r+stone)*2, crown+stone-foot, SHADE)
    arch(p, 0, -.054, foot, 2*r, crown-foot, FRAME)
    for side in (-1, 1):
        x = side*(r+stone/2)
        p.box((x,-.109,(spring+foot)/2), (stone,.19,spring-foot), STONE, .013, seg=1)
        p.box((x,-.127,spring-.054), (stone+.074,.235,.107), EDGE, .01, seg=1)
        p.box((x,-.122,.208), (stone+.045,.245,.35), SHADE, .018, seg=1)
    for j in range(13):
        a,b = (j+.014)*pi/13, (j+.986)*pi/13
        outer = r+stone+(.048 if j==6 else 0)
        points = [(rr*cos(t), spring+rr*sin(t)) for rr,t in
                  ((r,a),(outer,a),(outer,b),(r,b))]
        p.cut(points, -.102, .26 if j==6 else .192, EDGE if j in (1,6,11) else STONE)
    p.box((0,-.092,spring), (2*r,.084,.093), '6A4535', .009, seg=1)
    for j in range(1,8):
        t = pi*j/8
        p.stick((0,-.096,spring),(r*cos(t),-.096,spring+r*sin(t)),.018, 'BF8B5C', n=5)
    # Extend the stone below the door to meet sloping paving on both sides.
    p.box((0,-.152,-.041), (2*r+.35,.36,.34), STONE, .017, seg=1)
    if entrance:
        for i in (-1,1):
            x = i*r/2
            p.box((x,-.09,1.034), (r-.029,.082,1.903), '7B442D', .014, seg=1)
            for h in (.48,1.246,1.781):
                size = .66 if h<1.6 else .235
                p.box((x,-.133,h), (.77,.026,size), '542F2B', .009, seg=1)
                p.box((x,-.155,h), (.674,.047,size-.098), '97553A', .018, seg=1)
            p.oval((i*.121,-.209,1.075),(.057,.054,.071),HONEY,n=7)
            p.oval((i*.121,-.161,1.073),(.076,.03,.107),'855028',n=6)
    else:
        p.box((0,-.087,1.134), (1.22,.058,1.825), GLASS, .012, seg=1)
        p.box((0,-.123,1.807), (1.18,.019,.488), '87A2A3', 0)
        for j in range(-2,3):
            p.box((j*.237,-.148,1.117),(.029,.032,1.821),IRON,0)
        for z in (.52,1.176,1.738):
            p.box((0,-.158,z),(1.307,.042,.044),IRON,0)
        p.box((0,-.127,.171),(1.43,.234,.227),STONE,.013,seg=1)


def masonry(p, spring, r, width, count, palette, depth):
    """Individual wedge stones, alternating with narrow mortar joints."""
    arch(p,0,-.015,0,2*(r+width),spring+r+width,SHADE)
    for i in range(count):
        a,b = (i+.033)*pi/count, (i+.967)*pi/count
        outer = r+width
        p.cut([(v*cos(t),spring+v*sin(t)) for v,t in
               ((r,a),(outer,a),(outer,b),(r,b))],
              -.09,depth,palette[i%len(palette)])


def brick_portal(p):
    """A little arched entrance with brick piers and a green boarded door."""
    r, spring = .849,2.053
    def crown(x):
        return spring+(r*r-x*x)**.5-.017

    brick = ('B86546','D9875F','CC7754','BD6E4A','DF8859')
    masonry(p,spring,r,.205,27,brick,.165)
    arch(p,0,-.046,0,2*r,spring+r,'123631')
    for s in (-1,1):
        for i in range(13):
            p.box((s*(r+.095),-.103,.079+i*.158),(.204,.167,.147),
                  brick[(i+s)%len(brick)],0)
        p.box((s*(r+.097),-.131,2.002),(.287,.254,.118),STONE,.013,seg=1)
        p.box((s*(r+.097),-.126,.193),(.259,.249,.404),SHADE,.014,seg=1)
        # Each plank meets the underside of the brick arch.
        for j in range(5):
            x1,x2 = sorted((s*(j*.168+.009),s*((j+1)*.168-.005)))
            p.cut([(x1,.08),(x2,.08),(x2,crown(x2)),(x1,crown(x1))],
                  -.089,.052,('2B6960','34766A','326D61')[j%3])
        for z in (.416,1.86):
            p.box((s*.449,-.138,z),(.718,.066,.059),'173A35',.007,seg=1)
            for x in (.141,.39,.643):
                p.oval((s*x,-.178,z),(.026,.015,.026),'C58D48',n=6)
        p.box((s*.432,-.143,1.249),(.495,.058,.493),'21574F',.029,(0,pi/4,0),seg=1)
        p.box((s*.432,-.174,1.249),(.377,.041,.377),'41826C',.019,(0,pi/4,0),seg=1)
        p.oval((s*.112,-.16,.986),(.057,.048,.077),HONEY,n=7)
    p.box((0,-.143,-.04),(2.18,.356,.332),STONE,.016,seg=1)


def stone_portal(p):
    """Rusticated sandstone, a bowed grille and a pair of brass drop rings."""
    r, spring = .925,2.127
    sand = ('D7AF82','E7C59D','EBCBA7','DFC095','F2D1A8')
    masonry(p,spring,r,.299,11,sand,.267)
    arch(p,0,-.045,0,r*2,r+spring,'476069')
    p.box((0,-.095,1.109),(1.85,.109,2.066),'46271D',.024,seg=1)
    for side in (-1,1):
        for i in range(6):
            w = .345 if i%2 else .292
            p.box((side*(r+w*.5),-.106,(i+.5)*spring/6),(w,.254,spring/6-.014),
                  sand[(i+side)%5],.018,seg=1)
        p.box((side*(r+.166),-.127,spring-.015),(.416,.31,.117),EDGE,.014,seg=1)
        x = side*.454
        p.box((x,-.133,1.117),(.874,.052,1.924),'784332',.009,seg=1)
        for z,h in ((.484,.509),(1.264,.917),(1.923,.277)):
            p.box((x,-.158,z),(.732,.036,h),'421F1D',.009,seg=1)
            p.box((x,-.177,z),(.645,.058,h-.077),'935638',.022,seg=1)
        p.oval((x,-.213,1.291),(.121,.034,.121),'703B23',n=8)
        p.oval((x,-.263,1.318),.057,HONEY,n=7)
        p.line([(x+.097*cos(i*pi/6),-.276,1.226+.097*sin(i*pi/6))
                for i in range(13)],.018,'E8AD48',n=5)
    p.box((0,-.119,spring),(2*r,.132,.122),'46271D',.017,seg=1)
    for d in (.31,.772):
        p.line([(d*cos(j*pi/18),-.102,spring+d*sin(j*pi/18))
                for j in range(19)],.019,IRON,n=5)
    for j in range(1,8):
        t = pi*j/8
        p.stick((.29*cos(t),-.109,spring+.29*sin(t)),
                (r*cos(t),-.109,spring+r*sin(t)),.02,IRON,n=5)
        p.oval((.775*cos(t),-.129,spring+.775*sin(t)),.031,HONEY,n=5)
    p.cut([(-.11,2.953),(.11,2.953),(.181,3.407),(-.181,3.407)],-.149,.287,EDGE)
    p.box((0,-.143,-.04),(2.493,.356,.332),STONE,.016,seg=1)


def casement(p):
    """Square-headed street window with a pair of flowerpots on the sill."""
    p.box((0,-.045,1.683),(1.631,.114,2.104),STONE,.022,seg=1)
    p.box((0,-.097,1.694),(1.346,.1,1.918),'484135',.012,seg=1)
    for i,colour in enumerate(('456068','6A8991','89A5A9')):
        p.box((0,-.148,1.104+i*.596),(1.194,.036,.562),colour,0)
    p.box((0,-.176,1.711),(.068,.056,1.782),FRAME,0)
    p.box((0,-.13,2.744),(1.787,.247,.131),EDGE,.014,seg=1)
    p.box((0,-.113,2.581),(1.587,.186,.064),SHADE,0)
    p.box((0,-.218,.688),(1.924,.454,.164),EDGE,.019,seg=1)
    for side in (-1,1):
        p.box((side*.639,-.135,.542),(.162,.221,.237),STONE,.014,seg=1)
        x = side*.414
        p.turn((x,-.308,.77),[(0,.13),(.206,.173),(.207,.191),(.268,.19)],
               'BD5734',n=9)
        p.oval((x,-.313,1.047),(.243,.147,.122),'53773D',n=8)
        for k in range(3):
            p.oval((x+.139*(k-1),-.355,1.171+.059*sin(k+side)),
                   (.091,.086,.084),('F04837','FFB15A','F85B43')[k],n=7)


def workshops():
    # Display the complete kit in front of the trees in the editable project.
    # The walk uses the individual meshes and places them against each wall.
    wall = Part('Prospetti',at=(-17,-8,0))
    opening(Part('Portone', wall, at=(-6.4,0,0)), True)
    opening(Part('Bottega', wall, at=(-3.2,0,0)), False)
    brick_portal(Part('PortaVerde', wall))
    casement(Part('Davanzale', wall, at=(3.2,0,0)))
    stone_portal(Part('PortaNobile', wall, at=(6.4,0,0)))

    upstairs(Part('Finestra', wall, at=(-6.4,0,5.08)), '416D59', closed=False)
    upstairs(Part('Persiane', wall, at=(-3.2,0,5.08)), '6D4836', closed=True)
    upstairs(Part('PalazzoWindow', wall, at=(0,0,5.08)), None, closed=False)
    balcony(Part('Balcone', wall, at=(-6.4,0,4.14)))
    sconce(Part('Applique', wall, at=(-4.8,0,3.98)))
    ledge(Part('Fascia', wall, at=(-6.4,0,3.58)))
    ledge(Part('Cornice', wall, at=(-6.4,0,6.45)), eaves=True)
    pier(Part('Parasta', wall, at=(4.8,0,0)))


def upstairs(p, colour, closed):
    """The origin sits at the centre of a window on the piano nobile."""
    p.box((0,-.021,0), (1.262,.12,1.82), STONE, .019, seg=1)
    p.box((0,-.085,.014), (1.022,.08,1.614), FRAME, .017, seg=1)
    for z, width, depth in ((-.906,1.394,.238),(.933,1.364,.165)):
        p.box((0,-depth*.5,z),(width,depth,.113),EDGE,.014,seg=1)
    if not closed:
        for i,col in enumerate(('385255','54757A','87ADB1')):
            p.box((0,-.129,-.481+i*.51),(.928,.028,.465),col,0)
        p.box((0,-.145,.019),(.04,.023,1.535),STONE,0)
        for z in (-.232,.284):
            p.box((0,-.144,z),(.941,.023,.04),STONE,0)
    if colour:
        for side in (-1,1):
            x = side*(.262 if closed else .845)
            p.box((x,-.15,.016),(.501,.086,1.625),colour,.014,seg=1)
            for i in range(10):
                p.box((x,-.205,-.629+.142*i),(.416,.036,.115),colour,0,(-.262,0,0))
            for z in (-.599,.62):
                p.box((x-side*.19,-.221,z),(.077,.044,.087),IRON,0)
    else:
        p.box((0,-.134,1.028),(1.623,.263,.093),STONE,.011,seg=1)
        p.box((0,-.153,1.101),(1.756,.299,.065),EDGE,.009,seg=1)
        for side in (-1,1):
            p.box((side*.524,-.119,.817),(.199,.161,.161),SHADE,0)
            p.box((side*.524,-.12,-.988),(.19,.132,.179),STONE,.021,seg=1)


def balcony(p):
    p.box((0,-.298,-.025),(1.93,.62,.152),STONE,.02,seg=1)
    p.box((0,-.314,.045),(2,.658,.063),EDGE,.011,seg=1)
    for sign in (-1,1):
        p.box((.576*sign,-.195,-.148),(.186,.316,.25),SHADE,.028,seg=1)
        p.box((.897*sign,-.268,.816),(.042,.568,.035),IRON,0)
        p.box((.898*sign,-.304,.429),(.028,.031,.759),IRON,0)
    for z in (.191,.795):
        p.box((0,-.546,z),(1.835,.058,.053),IRON,0)
    for i in range(11):
        x=(i-5)*.179
        p.box((x,-.54,.428),(.031,.035,.765),IRON,0)
        if i%2==0:
            p.oval((x,-.54,.671),(.039,.039,.087),IRON,n=5)
    p.box((0,-.514,.79),(1.247,.228,.197),'B75B36',.014,seg=1)
    p.box((0,-.523,.876),(1.318,.245,.068),'E67C50',.009,seg=1)
    for i in range(7):
        x = (i-3)*.188
        p.oval((x,-.57,.907),(.17,.13,.141),('45753A','809339')[i%2],n=6)
        for j in range(2):
            p.oval((x+.056*j,-.621-j*.039,1.003+.083*cos(i*2.15+j*2.9)),
                   (.072,.061,.071),('D6272B','FF7251','FFF1C9')[(i+2*j)%3],n=6)
        if i in (0,2,5):
            p.oval((x,-.668,.777),(.087,.054,.178),'36662E',(0,.43*sin(i),0),n=6)


def sconce(p):
    p.box((0,-.041,-.036),(.155,.116,.63),IRON,.031,seg=1)
    p.line([(0,-.067,.168),(0,-.426,.297),(0,-.82,.33),
            (0,-.98,.241),(0,-1.018,.123),(0,-.97,.048),(0,-.915,.101)],.042,IRON,6)
    p.line([(0,-.102,-.237),(0,-.343,-.193),(0,-.54,-.055),
            (0,-.693,.157),(0,-.782,.181),(0,-.852,.134)],.031,IRON,6)
    p.stick((0,-.798,.318),(0,-.798,-.102),.028,IRON,n=7)
    p.turn((0,-.798,0),[(-.21,.273),(-.157,.265),(-.036,.094),(-.012,.077)],IRON,n=6)
    p.turn((0,-.798,0),[(-.679,.132),(-.209,.233)],'FFDB87',n=6)
    p.turn((0,-.798,0),[(-.811,.034),(-.701,.168),(-.652,.158)],IRON,n=6)
    for i in range(6):
        a=i*pi/3
        p.stick((.132*cos(a),-.798+.132*sin(a),-.68),
                (.233*cos(a),-.798+.233*sin(a),-.193),.016,IRON,n=5)
    p.oval((0,-.797,-.806),.058,HONEY,n=7)


def ledge(p, eaves=False):
    """Single-metre section. Three scales the horizontal axis to the facade."""
    p.box((0,-.064,-.09), (1,.13,.084), SHADE, 0)
    p.box((0,-.092,-.005), (1,.184,.128), STONE, 0)
    p.box((0,-.133,.06), (1,.266,.047), EDGE, 0)
    if eaves:
        p.box((0,-.142,.111), (1,.292,.061), '905336', 0)
        p.box((0,-.185,.186), (1,.37,.09), 'BA5936', 0)


def pier(p):
    """A 3.6 m high, shallow ashlar strip at a corner or between arches."""
    for j in range(8):
        p.box((0,-.076,.22+j*.45),(.526 if j%2 else .437,.155,.438),
              ('E6BE94','ECCCA3','F6D6AD')[j%3],.019,seg=1)
    p.box((0,-.114,.084),(.6,.232,.403),SHADE,.018,seg=1)
    p.box((0,-.101,3.422),(.628,.204,.166),STONE,.012,seg=1)
