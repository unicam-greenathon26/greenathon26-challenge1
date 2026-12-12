"""The little festival company. Local +X is screen right, -Y faces the viewer."""
from math import sin, cos, pi, tau

from model import Part, frames

GOLD = 'F9BD43'
SUN = 'FFDE73'
IVORY = 'FFF2CF'
RED = 'D52E35'
BLUE = '2596DF'
GREEN = '159060'
DARK = '172E40'
BROWN = '67301E'
CHESTNUT = '51271D'
INK = '291C25'
LEATHER = '743622'
SKIN = ['FFBC83', 'C37951', 'F3A879', '995137']
BLUSH = ['F48068', 'B45340', 'E67559', '8C4036']
HAIR = [CHESTNUT, '291C25', '9C4521', '331F25']


def plume(parent, side=1, color=IVORY, sweep=1):
    feather = Part('Ostrich plume', parent, (side*.48,-.41,.4))
    points = []
    for i in range(13):
        f = i/12
        pt = (side*(.29*f+.33*f*f)*sweep,.22*f,1.14*f-.69*f*f)
        points.append(pt)
        if i not in (0,12):
            feather.oval(pt, (.079*sin(pi*f)**.55,.044,.138*sin(pi*f)**.36),
                         color, rot=(0, side*(.28+f*1.59), 0), n=10)
    feather.line([(x,y-.03,z) for x,y,z in points],.012,GOLD)
    parent.oval((side*.49,-.435,.38),(.087,.054,.084),GOLD)
    parent.oval((side*.49,-.475,.38),(.054,.028,.052),SUN)
    for f,t in frames():
        feather.key(f,rot=(.15*sin(3*t),side*(.09*sin(5*t)+.06*cos(2*t)),.1*cos(4*t)))


def face(head, cloth, look, hat=True, role=None):
    if role:
        from expressions import pivots, pose
        neck, brows, smile = pivots(head)
    else:
        brows = smile = head
    skin, hair = SKIN[look], HAIR[look]
    head.turn((0,0,0), [
        (-.54,.11,.14,0,-.05),(-.53,.22,.21,0,-.055),(-.48,.36,.33,0,-.044),
        (-.395,.475,.41,0,-.035),(-.28,.566,.49,0,-.02),(-.17,.602,.536),
        (-.05,.613,.55),(.1,.601,.536),(.25,.58,.48),(.4,.51,.42),(.5,.4,.36),
        (.57,.22,.22),(.605,.05,.05)], skin,32)
    eyes = Part('Blink', head, (0,-.509,-.064))
    for side in (-1,1):
        head.oval((side*.596,-.028,-.105),(.131,.109,.159),skin, n=20)
        head.oval((side*.645,-.108,-.106),(.063,.037,.091),BLUSH[look])
        turn = (0, 0, side*.32)
        eyes.oval((side*.221,-.008,0), (.073,.048,.098),INK,turn,20)
        eyes.oval((side*.209,-.054,.037), (.024,.011,.024),'FFFDF0', turn,12)
        head.oval((side*.359,-.427,-.209),(.106,.021,.054),BLUSH[look],(.23,0,side*.54))
        for j in range(3):
            head.oval((side*(.312+j*.033),-.478+j*.02,-.165-(j%2)*.028),.012,'BB6045',n=8)
        origin = brows.obj.location if role else (0,0,0)
        brow = ((.136,-.528,.096),(.19,-.511,.131),(.25,-.494,.136),(.31,-.464,.109))
        brows.line([(side*x,y-origin[1],z-origin[2]) for x,y,z in brow], [.014,.026,.027,.014],hair)
    # A shallow smile follows the curve of the cheeks.
    head.oval((0,-.55,-.176),(.065,.067,.054),skin)
    arc = (i*pi/12 for i in range(13))
    if role:
        smile.line([(.118*cos(t),-.016*cos(t)**2,.059*(1-sin(t))) for t in arc],.017,'76282A')
        pose(role,neck,eyes,brows,smile)
    else:
        head.line([(.118*cos(t),-.482-.01*cos(t)**2,-.282-.059*sin(t)) for t in arc],.017,'76282A')
        for f,t in frames(2):
            u = t/tau
            blink = max(max(0, 1-abs(u-v)/.021) for v in (.18,.71))
            eyes.key(f,scale=(1,1,1-.94*blink))
    # Curled fringe, a bob at the nape, and a pleated velvet cap.
    head.oval((0,.14,.138),(.65,.55,.556),hair,n=24)
    for i in range(12):
        t = i*pi/11
        head.oval((.548*cos(t),.1+.39*sin(t),-.133+.04*sin(t*4)),(.15,.168,.243),hair,
                  rot=(.15, .12*sin(t*4),t))
    for j in (-1,1):
        head.oval((j*.532,-.265,.193),(.098,.135,.26),hair,(.08,j*.26,0))
    for i in range(7):
        a = (i-3)*.295
        head.oval((.53*sin(a),-.46*cos(a),.309+.048*sin(a*3+.4)),(.157,.107,.144),hair,
                  rot=(0,.7,a),n=18)
    if hat:
        head.turn((0,.02,0),[(.287,.62,.56),(.31,.676,.6),(.398,.68,.608),(.41,.64,.59)],LEATHER,32)
        head.turn((0,.02,0),[(.315,.676,.604),(.32,.68,.608),(.344,.68,.608),(.347,.676,.604)],GOLD,32)
        head.turn((0,0,0),[(.35,.61,.55),(.38,.702,.632),(.47,.757,.663,-.055,.055),
                           (.598,.71,.64,-.093,.138),(.68,.53,.49,-.12,.19),(.735,.28,.31,-.13,.23),
                           (.742,.08,.08,-.12,.27)],cloth,40,pleat=.015)
        head.oval((-.12,.27,.745),(.091,.091,.045),GOLD)
        plume(head,side=-1 if role in ('lane-left','street-left','march-blue') else 1,
              sweep=.72 if role in ('lane-centre','street-centre') else 1)
    else:
        head.turn((0,0,0),[(.339,.67,.614),(.428,.676,.626)],GOLD,36)
        for k in range(12):
            a = k*tau/12
            head.oval((.667*sin(a),-.62*cos(a),.443),.052,IVORY,n=10)


def jacket(top, cloth, contrast, skin, satchel):
    top.cylinder((0,0,.79),.162,.24,skin)
    top.turn((0,0,0), [(-.1,.38,.291),(-.056,.386,.30),(.13,.316,.242),(.356,.343,.27),
                       (.515,.389,.286),(.633,.362,.258),(.705,.281,.227),(.726,.155,.16)],cloth,32)
    top.turn((0,0,0), [(-.113,.372,.287),(-.09,.392,.302),(-.047,.39,.306)], GOLD,28)
    top.turn((0,0,0),[(.077,.345,.27),(.106,.35,.272),(.193,.341,.265),(.211,.327,.256)],LEATHER,28)
    top.box((0,-.273,.145),(.179,.042,.133),GOLD,.017)
    top.box((0,-.3,.145),(.115,.031,.072),BROWN,.01)
    top.oval((0,0,.738),(.35,.312,.095),contrast,n=30)
    for sign in (-1,1):
        top.oval((.13*sign,-.221,.688), (.15,.069,.11),contrast,(0,sign*-.35,0))
    top.oval((0,-.304,.658),(.063,.031,.063),GOLD)
    # Repeated three-arch crest, visible from both sides while walking.
    for sign in (-1,1):
        top.oval((0,sign*.275,.433),(.156,.026,.156),contrast,n=20)
        for i in (-1,0,1):
            top.box((i*.065,sign*.3,.43),(.044,.014,.134-.045*abs(i)),cloth,.006,seg=1)
    if satchel:
        top.oval((.304,-.153,.103),(.101,.082,.135),BROWN)
        top.oval((.311,-.213,.154),(.094,.036,.065),LEATHER)
        top.oval((.306,-.252,.142),.018,SUN,n=8)


def arm(top, side, cloth, skin, contrast):
    upper = Part('Sleeve',top,(side*.372,0,.583))
    upper.oval((0,0,-.102),(.171,.18,.212),contrast)
    for j in range(6):
        a = j*tau/6
        upper.oval((.129*cos(a),.129*sin(a),-.102), (.063,.052,.194),cloth,rot=(0,0,a),n=12)
    upper.cylinder((0,0,-.244),.143,.066,GOLD)
    upper.oval((0,0,-.335),(.12,.12,.143),contrast)
    lower = Part('Cuff',upper,(0,0,-.394))
    lower.turn((0,0,0), [(-.325,.091),(-.3,.105),(-.125,.124),(0,.111),(.082,.065)],contrast,14)
    lower.cylinder((0,0,-.275),.114,.112,LEATHER)
    lower.cylinder((0,0,-.304),.117,.022,GOLD)
    lower.oval((0,-.014,-.407),(.108,.123,.135),skin)
    lower.oval((-side*.082,-.095,-.377),(.055,.058,.081),skin,(.45,0,0))
    return upper,lower


def leg(root, side, cloth):
    thigh = Part('Hip',root,(side*.175,0,0))
    thigh.oval((0,0,-.184),(.168,.181,.277),cloth,n=18)
    thigh.cylinder((0,0,-.368),.135,.069,GOLD)
    shin = Part('Knee',thigh,(0,0,-.44))
    shin.oval((0,0,-.109),(.111,.118,.228),IVORY)
    shin.turn((0,0,0), [(-.464,.121),(-.39,.118),(-.243,.131),(-.196,.148)],LEATHER,16)
    shin.cylinder((0,0,-.208),.157,.092,'994D29')
    shin.oval((side*.149,-.04,-.211),.033,GOLD,n=10)
    foot = Part('Boot',shin,(0,0,-.44))
    foot.oval((0,-.059,-.023), (.142,.208,.136),LEATHER)
    foot.oval((0,-.15,-.064), (.148,.191,.099),LEATHER)
    foot.turn((0,-.085,-.132),[(-.043,.114,.215),(-.033,.149,.246),(.017,.153,.246),(.034,.144,.23)],'452729',20)
    return thigh,shin,foot


class Player:
    def __init__(self,parent,at,scale,cloth=RED,look=0,yaw=0,hat=True,role=None,satchel=True):
        self.body = Part('Festival guest',parent,at,(0,0,yaw),scale)
        self.root = Part('Balance',self.body,(0,0,1.04))
        self.top = Part('Doublet',self.root)
        self.head = Part('Smile',self.top,(0,0,1.347))
        contrast = DARK if cloth == GREEN else IVORY
        jacket(self.top,cloth,contrast,SKIN[look],satchel)
        face(self.head,cloth,look,hat,role)
        self.arms = [arm(self.top,side,cloth,SKIN[look],contrast) for side in (-1,1)]
        self.legs = [leg(self.root,side,DARK) for side in (-1,1)]

    def greet(self, phase=0, cheer=False):
        # The breath belongs in the chest. Keep both soles on their marks.
        self.root.obj.location.z = 1.056
        for f,t in frames(3):
            t += phase
            wave = .5+.5*cos(t*2)
            self.top.key(f,at=(0,0,.009*sin(2*t)),rot=(.02*sin(4*t),.058*cos(2*t),.105*sin(2*t)))
            self.head.key(f,rot=(-.236+.061*cos(4*t),.092*sin(2*t),.17*sin(t)))
            for side,(a,b) in zip((-1,1),self.arms):
                if side == 1 or cheer:
                    up = .97 if cheer else .27+.73*wave
                    a.key(f,rot=(-.26,-side*(.36+1.01*up),-.16*side))
                    b.key(f,rot=(-.34,-side*(.54+.81*up+.386*cos(9*t)*wave),0))
                else:
                    a.key(f,rot=(.13*sin(2*t),.3+.059*cos(4*t),0))
                    b.key(f,rot=(-.39,.05,0))


def owl_model(parent, at, scale, separate_eyes=False, fixed_toes=True):
    """Build the same character for the tabletop, film and walking guide."""
    wings = []
    bird = Part('Pip',parent,at,(0,0,-.17),scale)
    umber, tawny, face_color = '663535','B9632D','FFF2D6'
    bird.oval((0,0,.39),(.385,.334,.396),tawny,n=20)
    bird.oval((0,-.112,.382),(.316,.27,.325),face_color,n=20)
    for i in range(-1,2):
        bird.oval((i*.109,-.368+.018*abs(i),.317),(.034,.013,.043),GOLD,(0,i*.3,0),n=10)
    head = Part('Owl gaze',bird,(0,-.011,.86))
    head.oval((0,0,0),(.531,.42,.465),tawny,n=26)
    eyes = [Part('Owl blink',head,(0,-.37,.009)) for _ in range(2 if separate_eyes else 1)]
    for sign in (-1,1):
        a = sign*.212
        lid = eyes[-1 if sign>0 else 0]
        head.oval((sign*.368,-.012,.29),(.113,.17,.23),umber,rot=(0,sign*.59,0))
        head.oval((a,-.27,0),(.265,.175,.306),face_color,rot=(0,sign*.3,0))
        lid.oval((a,-.052,0),(.176,.061,.185),GOLD,n=20)
        lid.oval((a,-.077,0),(.146,.077,.156),INK,n=18)
        lid.oval((a-.035,-.146,.053),.039,'FFFFFF',n=12)
        lid.oval((a+.072,-.14,-.043),.015,IVORY,n=10)
        head.oval((a*1.35,-.421,-.169),(.063,.015,.029),'F8A35C')
        if fixed_toes:
            for x in (-1,0,1):
                bird.oval((sign*.16+x*.055,-.132,.047),(.039,.088,.052),GOLD,n=12)
        wing = Part('Flight feather',bird,(sign*.302,0,.549))
        wing.oval((sign*.136,.014,-.152),(.155,.109,.29),umber,rot=(0,-sign*.579,0))
        for j in range(3):
            wing.oval((sign*(.181+j*.082),.004,-.33+j*.047),(.089,.071,.21-j*.018),
                      (tawny,'91462B','84452F')[j],rot=(0,-sign*.526,0),n=12)
        wings.append(wing)
    head.turn((0,-.442,-.144),[(-.052,.008),(.076,.082),(.099,.073),(.144,.017)],'FFA727',12)
    return bird,head,eyes if separate_eyes else eyes[0],wings


def owl(parent, at, scale=1, fly=True):
    """The courtyard owl banks, beats its wings and settles back onto its perch."""
    bird,head,lid,wings = owl_model(parent,at,scale)
    for sign,wing in zip((-1,1),wings):
        for f,t in frames(2):
            lift = max(0,-cos(t))
            wing.key(f,rot=(.091,-sign*(.03+.111*sin(2*t)+lift*(.973+.672*cos(16*t))*fly),0))
    for f,t in frames(2):
        lift = max(0,-cos(t))**1.25 if fly else 0
        bird.key(f,at=(at[0]+lift*.173,at[1]-.12*lift,at[2]+lift*(.765+.084*cos(8*t))),
                 rot=(.023*sin(3*t),lift*.13*sin(t*2),-.261+.184*cos(t)))
        head.key(f,rot=(-.225+.086*sin(t*4),.13*cos(t*2),.29*sin(2*t)))
        lid.key(f,scale=(1,1,1-.94*max(0,cos(2*t+1.23))**58))
