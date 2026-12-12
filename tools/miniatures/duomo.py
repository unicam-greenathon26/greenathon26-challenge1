"""An original tabletop study of the cathedral facing Piazza Cavour.

The web walk also uses the central Duomo assembly at street scale. Keep the
storybook plinth, plants and Pip outside it. All fronts face Blender -Y.
"""
from math import cos, sin, tau, pi
from model import Part, X, frames
from scenery import stage, arch, roof, cypress, shrub, flowers, volume
from actors import DARK, GOLD, IVORY, BROWN, RED, BLUE, owl

ROSE = 'E99973'
BRICK = 'BE6048'
CREAM = 'FFDFB1'
LIGHT = 'FFF2DA'
SAND = 'DB9969'
INLAY = 'A75547'
SLATE = '34485D'
VERDIGRIS = '58777C'
PANE = '344A59'


def portico(p):
    """Five true openings, cream trim and the raised front steps."""
    p.box((0,1.024,1.194),(4.53,1.407,2.38),ROSE,.025)
    p.box((0,.068,1.844),(4.574,.629,1.064),ROSE,.016)
    for i in range(3):
        p.box((0,-.157+i*.111,.015+i*.054),(4.94-.118*i,1.099-.224*i,.082),
              CREAM if i>0 else SAND,.016,seg=1)
    r, spring = .364, .903
    for i in range(-2,3):
        x = i*.9
        # The intrados continues through the depth of the wall.
        contour = [(x-r*cos(j*pi/18),spring+r*sin(j*pi/18)) for j in range(19)]
        p.cut(contour+[(x+r,1.356),(x-r,1.356)],.009,.489,ROSE)
        p.line([(x-r,-.244,.142), *((u,-.244,z) for u,z in contour),
                (x+r,-.244,.142)],.022,CREAM,6)
        for side in (-1,1):
            p.box((x+side*(r+.02),-.245,.896),(.107,.101,.048),LIGHT,.007,seg=1)
        p.box((x,-.242,1.282),(.091,.085,.081),CREAM,.008,seg=1)
        # Recessed doors, panels and fanlights visible through each bay.
        arch(p,x,.286,.149,.551,1.008,PANE,BRICK)
        for side in (-1,1):
            p.box((x+side*.126,.242,.488),(.233,.067,.669),BROWN,.009,seg=1)
            for k in range(2):
                p.box((x+side*.126,.196,.323+k*.318),(.163,.029,.236),'8D4632',.009,seg=1)
            p.oval((x+side*.048,.152,.509),.018,GOLD,n=6)
        p.box((x,-.249,1.788),(.486,.066,.829),CREAM,.014,seg=1)
        p.box((x,-.286,1.803),(.382,.053,.695),BROWN,.011,seg=1)
        p.box((x,-.315,1.804),(.335,.022,.625),PANE,0)
        p.box((x,-.33,2.033),(.339,.013,.162),VERDIGRIS,0)
        p.box((x,-.342,1.808),(.019,.02,.641),SAND,0)
        for z in (1.683,1.937):
            p.box((x,-.342,z),(.349,.025,.02),SAND,0)
        for z in (1.421,2.203):
            p.box((x,-.299,z),(.572,.15,.057),LIGHT,.009,seg=1)
        for j in range(-3,4):
            p.box((x+j*.077,-.389,1.503),(.022,.035,.16),CREAM,0)
        p.box((x,-.383,1.588),(.572,.064,.043),LIGHT,.005,seg=1)
    for j in range(6):
        x=(j-2.5)*.9
        p.box((x,.035,.747),(.18,.553,1.223),ROSE,.009,seg=1)
        p.box((x,-.274,1.308),(.125,.144,2.195),LIGHT,.011,seg=1)
        for z,w,h,c in [(.219,.185,.182,CREAM),(.342,.157,.064,LIGHT),
                        (1.366,.152,.072,CREAM),(2.263,.176,.097,SAND),(2.326,.229,.056,LIGHT)]:
            p.box((x,-.286,z),(w,.202,h),c,.008,seg=1)
    for z,col,w,d,h in [(1.372,CREAM,4.676,.105,.059),(2.382,CREAM,4.717,.164,.081),
                        (2.454,LIGHT,4.791,.235,.061),(2.499,BRICK,4.845,.25,.041)]:
        p.box((0,-.241,z),(w,d,h),col,.009,seg=1)
    for y,z,w,h,col in [(-.287,2.349,1.612,.61,LIGHT),(-.367,2.392,1.351,.478,SAND),
                        (-.442,2.435,1.154,.371,ROSE)]:
        p.cut([(-w,z),(w,z),(0,z+h)],y,.162,col)
    for j in (-1,1):
        p.stick((j*1.624,-.382,2.345),(0,-.382,2.983),.039,CREAM,8)
    p.box((0,-.418,2.362),(3.221,.218,.051),LIGHT,.009,seg=1)
    p.cylinder((0,-.534,2.572),.119,.043,CREAM,.01,X,n=22)
    p.cylinder((0,-.559,2.572),.084,.019,BRICK,.005,X,n=20)
    p.stick((0,-.363,2.974),(0,-.363,3.271),.021,GOLD,8)
    p.stick((-.092,-.363,3.166),(.092,-.363,3.166),.021,GOLD,8)
    roof(p,0,.724,2.404,4.62,1.923,.499)
    for side in (-1,1):
        for i in range(3):
            y=.512+i*.47
            p.box((side*2.267,y,1.627),(.042,.264,.549),BRICK,.014,seg=1)
            p.box((side*2.294,y,1.638),(.026,.193,.458),PANE,0)
        for z in (.426,2.333):
            p.box((side*2.276,.817,z),(.095,1.77,.079),CREAM,.009,seg=1)


def clock_face(p, side):
    # The two faces have different grounds, like the view from the square.
    pale, dark = (LIGHT,SLATE) if side > 0 else (SLATE,LIGHT)
    for y,r,tone in [(-.519,.333,SAND),(-.551,.302,CREAM),(-.573,.259,pale)]:
        p.cylinder((0,y,.594),r,.035,tone,.009,X,n=36)
    for j in range(12):
        a=j*tau/12
        p.box((.211*sin(a),-.596,.594+.211*cos(a)),(.02,.019,.055 if j%3==0 else .036),
              dark,.003,(0,a,0),seg=1)
    for angle,length in [(-1.097,.134),(1.151,.185)]:
        p.stick((0,-.608,.594),(length*sin(angle),-.608,.594+length*cos(angle)),.014,dark,7)
    p.oval((0,-.62,.594),.037,GOLD,n=7)


def tower(base,side):
    p = Part('Campanile',base,(side*1.564,.431,2.496))
    p.box((0,0,.329),(1.017,1.017,1.329),ROSE,.026)
    clock_face(p,side)
    for h,w,d,c in [(.961,1.028,.116,CREAM),(1.035,1.07,.06,SAND),
                    (1.094,1.035,.059,LIGHT),(2.093,1.029,.089,CREAM),
                    (2.152,1.088,.059,LIGHT),(2.204,1.07,.044,BRICK)]:
        p.box((0,0,h),(w,w,d),c,.015,seg=1)
    for x in (-1,1):
        for y in (-1,1):
            p.box((.381*x,.381*y,1.583),(.255,.255,.989),ROSE,.013,seg=1)
            p.box((.384*x,.381*y,1.769),(.266,.266,.065),CREAM,.008,seg=1)
    for j in range(4):
        trim = Part('Belfry arcade',p,rot=(0,0,j*pi/2))
        edge = [(-.255*cos(t*pi/14),1.762+.255*sin(t*pi/14)) for t in range(15)]
        trim.cut(edge+[(.255,2.094),(-.255,2.094)],-.383,.244,ROSE)
        trim.line([(-.255,-.505,1.101), *[(x,-.505,z) for x,z in edge],
                   (.255,-.505,1.101)],.021,CREAM,6)
        for k in range(-2,3):
            trim.box((k*.096,-.511,1.191),(.031,.041,.173),LIGHT,.004,seg=1)
        trim.box((0,-.515,1.282),(.573,.1,.049),LIGHT,.01,seg=1)
    # The clapper lags the shell slightly on each swing.
    bell = Part('Campana',p,(0,-.197,1.936))
    bell.turn((0,0,0),[(-.493,.19),(-.457,.216),(-.434,.209),(-.412,.172),
                       (-.317,.136),(-.18,.114),(-.139,.083),(-.127,.034)],'F4A638',16)
    bell.cylinder((0,0,-.086),.033,.159,'825137',.008,n=10)
    clapper = Part('Battaglio',bell,(0,0,-.215))
    clapper.cylinder((0,0,-.148),.015,.287,BROWN,.004,n=7)
    clapper.oval((0,0,-.316),.059,GOLD,n=10)
    for f,t in frames(2):
        a = (5 if side<0 else 6)*t + side*.924
        amplitude = .417 + .112*cos(2*t+side)
        bell.key(f,rot=(0,amplitude*sin(a),0))
        clapper.key(f,rot=(0,-.18*sin(a-.875),0))
    p.turn((0,0,0),[(2.231,.565),(2.285,.547),(2.348,.455),
            (2.427,.333),(2.467,.288)],SLATE,8,(0,0,pi/8))
    p.turn((0,0,0),[(2.463,.308),(2.504,.315),(2.593,.242),
            (2.642,.111),(2.708,.044)],VERDIGRIS,8,(0,0,pi/8))
    for j in range(8):
        a=tau*(j+.5)/8
        p.stick((.29*sin(a),.29*cos(a),2.511),(.065*sin(a),.065*cos(a),2.692),
                .013,SLATE,6)
    p.oval((0,0,2.733),.057,GOLD,n=10)
    p.cylinder((0,0,2.794),.017,.103,GOLD,.006,n=8)


def piccione(base, x, y, yaw, size, phase):
    """Two visitors to the piazza. Feet stay put as they dip for crumbs."""
    feet = Part('Piccione',base,(x,y,.084),(0,0,yaw),size)
    for s in (-1,1):
        a = .058*s
        feet.stick((a,.01,.016),(a,.029,.173),.014,'DA6A43',6)
        for toe in (-1,1):
            feet.stick((a,.01,.016),(a+.021*toe,-.058,.012),.012,'FF9043',6)
    body = Part('Piume',feet,(0,0,.167))
    body.oval((0,.009,.038),(.143,.222,.131),'9EADBA',(-.117,0,0))
    body.oval((0,.225,.053),(.098,.165,.044),SLATE,(.195,0,0),n=10)
    for s in (-1,1):
        body.oval((s*.106,.036,.049),(.058,.178,.099),'647890',(.178,0,0),n=12)
        for k in range(2):
            body.oval((s*(.158-.011*k),.058+.044*k,.049+.012*k),
                      (.01,.014,.078-.009*k),SLATE,(.4,0,0),n=8)
    head = Part('Colombino',body,(0,-.116,.061))
    head.oval((0,.006,.02),(.115,.114,.139),'23857F',(.209,0,0))
    head.oval((0,-.003,.114),.116,'455579')
    for s in (-1,1):
        head.oval((s*.095,-.057,.132),.026,'FFD265',n=10)
        head.oval((s*.107,-.068,.134),.018,DARK,n=8)
    head.oval((0,-.112,.093),(.04,.081,.028),'FF9943',(.225,0,0),n=10)
    for f,t in frames(2):
        u = t+phase
        dip = (.5+.5*cos(3*u))**9
        body.key(f,rot=(.659*dip+.03*sin(5*u),0,0))
        head.key(f,rot=(.444*dip+.073*sin(8*u),.147*sin(2*u),.53*cos(3*u)*(1-dip)))


def cathedral():
    base = stage('PiazzaCavour')
    p = Part('Duomo',base,(0,-.379,.092),scale=.87)
    portico(p)
    for side in (-1,1):
        tower(p,side)
        cypress(base,side*2.489,.99,3.015-.27*side)
        cypress(base,side*2.946,.069,2.053+.271*side)
        shrub(base,side*2.624,-.365,.958)
        shrub(base,side*3.267,-.53,.633)
        shrub(base,side*2.818,-1.057,.623)
        flowers(base,side*2.265,-1.137,.896)
        flowers(base,side*2.614,-1.546,.783)
        flowers(base,side*1.887,-2.116,.662)
    volume(base,(-1.296,-1.64,.089),-.248,RED,.531)
    owl(base,(-1.298,-1.635,.213),.54,fly=False)
    piccione(base,1.251,-1.567,-1.034,1.123,.2)
    piccione(base,.15,-1.984,1.764,.941,1.456)
    for x,y in [(.461,-1.904),(.776,-1.886),(.581,-1.641),(.941,-1.722),(.763,-2.086)]:
        base.oval((x,y,.097),(.031,.024,.021),'FFD887',n=6)
