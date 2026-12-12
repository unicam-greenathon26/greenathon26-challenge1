"""One builder per chapter of the animated story."""
from actors import BLUE, RED, Player, owl
from scenery import (stage, garden, casa, cathedral, tree, cypress, garland,
                     flowerbox, volume)


def camerino():
    p = stage('Camerino')
    garden(p)
    casa(p,-2.323,.357,1.331,2.57,'F9B374',.32)
    casa(p,-1.067,1.03,1.272,3.27,'FFDA88',.125)
    cathedral(p,1.227,1.02,1)
    tree(p,2.726,.05,2.411)
    cypress(p,-3,.033,2.79)
    flowerbox(p,-2.27,.232,1.206)
    flowerbox(p,-1,.91,2.395)
    garland(p,(-3,0,2.49),(2.975,.06,2.62),14,.42)
    hero = Player(p,(-.565,-1.317,.081),1.122)
    hero.greet()
    volume(p,(1.555,-1.227,.081),.13,BLUE,1.181)
    volume(p,(1.549,-1.223,.351),-.19,RED,1.092)
    owl(p,(1.56,-1.2,.613),1.12)
    return dict(focus=1.65,width=9.6,azimuth=.24)


def corteo():
    from performance import drummer, noble
    from actors import GREEN
    p = stage('Procession')
    garden(p)
    for j in range(4):
        casa(p,-2.445+j*1.613,1.08 if j in (1,2) else .26,1.536,2.52+j%2*.71,
             ('DC7644','F7C58F','F59266','FFCE73')[j],.245-.181*j)
    garland(p,(-3.172,.22,2.86),(3.16,.22,3.54),12,.472)
    noble(p,(.702,-.407,.062),.933,RED,2,-.196)
    noble(p,(-.739,-.31,.064),.93,'353350',0,.151)
    drummer(p,(-2.154,-1.232,.083),.808,BLUE,1,.25,0)
    drummer(p,(2.111,-1.273,.083),.847,GREEN,0,-.204,1.57)
    return dict(focus=1.48,width=9.55,azimuth=.48)


def corsa():
    from math import tau, cos, sin
    from model import Part, frames
    from actors import GOLD, IVORY, GREEN, LEATHER
    from performance import stride
    from scenery import shrub, flowers
    p = stage('The race',grass=False)
    for sign in (-1,1):
        tree(p,sign*3.026,.581,2.41)
        cypress(p,sign*3.37,-.636,1.574)
        shrub(p,sign*3.144,-1.176,.939)
        shrub(p,sign*2.824,-1.73,.456)
        flowers(p,sign*2.766,-1.921,.829)
        casa(p,sign*1.947,1.126,1.54,2.982,'E76D41',-sign*.34)
        p.cylinder((sign*2.675,.169,1.871),.053,3.664,LEATHER,n=12)
        p.oval((sign*2.675,.169,3.72),.116,GOLD,n=12)
    casa(p,0,1.77,1.82,3.456,'FFCF7F')
    garland(p,(-2.675,.169,3.656),(2.675,.169,3.656),11,.428)
    # The road rolls inside the plinth. Four turns of a 5.84m belt
    # cover the contact distance of nine running cycles.
    p.box((0,-.653,.086),(5.09,2.586,.097),LEATHER,.045)
    for side in (-1,1):
        p.box((side*2.527,-.653,.142),(.147,2.699,.184),GOLD,.043)
    for j in range(18):
        row = Part('Travelling stones',p)
        for k in range(8):
            row.box(((k-3.5)*.604,0,0),(.598,.319,.092),('FBC692','E9AD76','F9B981')[(j+k)%3],.019,seg=1)
        if j%3 != 0:
            for side in (-1,1):
                row.box((side*.816,0,.048),(.043,.292,.008),IVORY,0)
        for f,t in frames(1):
            d = ((t/tau*4+j/18)%1)*5.84
            if d <= 2.45:
                y,z = .572-d,.181
            elif d <= 2.92:
                y,z = -1.878,.181-(d-2.45)
            elif d <= 5.37:
                y,z = d-4.798,-.289
            else:
                y,z = .572,.181-(5.84-d)
            row.key(f,at=(0,y,z))
    for i in range(-5,6):
        x = i*.356
        p.box((x,-2.36,.096),(.349,.391,.078),(RED,IVORY,BLUE,IVORY,GREEN,IVORY)[(i+5)%6],.021)
    for j,(color,look) in enumerate([(BLUE,1),(GREEN,2),(RED,0)]):
        x,phase = (j-1)*1.648, (j-1)*2.1
        runner = Player(p,(x,-.754,.222),1.032,color,look)
        stride(runner,phase=phase)
        for f,t in frames():
            y = -.731-.282*cos(t+phase)
            runner.body.key(f, at=(x,y,.224),rot=(0,0,.077*cos(t+phase)))
    return dict(focus=1.578,width=9.52,azimuth=.58)


def vigilia():
    from model import Part
    from scenery import bonfire, basilica, candle
    from performance import drummer
    p = stage('The eve')
    garden(p)
    basilica(p)
    for side in (-1,1):
        cypress(p,side*2.545,.976,2.855)
        for j in range(3):
            candle(p,side*(1.18+j*.36),-2.084+j*.127,.082,.39+.152*j)
    drummer(p,(-1.928,-.836,.086),.952,RED,0,.553,0)
    drummer(p,(1.951,-.862,.086),.914,BLUE,1,-.556,3.14)
    bonfire(Part('Bonfire',p,(0,-1.336,0)))
    return dict(focus=1.575,width=9.6,azimuth=.104,night=True)


def spada():
    from math import tau, cos, sin
    from model import Part, frames, X
    from actors import GOLD, IVORY, GREEN, LEATHER
    from scenery import teams
    p = stage('The Palio')
    garden(p)
    for sign in (-1,1):
        tree(p,sign*2.75,.263,3.126)
        cypress(p,sign*2.308,1.346,3.682)
    for k,(main,other) in enumerate(teams):
        x = (k-1)*1.51
        p.cylinder((x+.612,1.213,2.073),.045,4.132,LEATHER,n=12)
        p.oval((x+.612,1.213,4.217),.105,GOLD)
        p.stick((x-.752,1.209,3.993),(x+.725,1.209,3.993),.051,GOLD)
        pennant = Part('Standard',p,(x,1.2,3.974))
        pennant.cut([(-.562,0),(-.562,-1.815),(0,-2.16),(.562,-1.815),(.562,0)],0,.043,main)
        for side in (-1,1):
            pennant.box((side*.47,-.028,-.883),(.064,.021,1.765),other,.004,seg=1)
        pennant.cylinder((0,-.044,-.696),.369,.037,GOLD,.013,X)
        pennant.cylinder((0,-.07,-.696),.326,.026,other,.01,X)
        for i in (-1,0,1):
            pennant.box((i*.159,-.091,-.704),(.105,.026,.354-abs(i)*.135),main,.011)
        for f,t in frames():
            pennant.key(f,rot=(.079*sin(3*t+k)+.145,0,.058*sin(3*t-k)))

    for j in range(3):
        p.box((0,-.942,.186+j*.191),(3.054-.336*j,1.844-.253*j,.198),'A93927',.052)
        p.box((0,-.942,.251+j*.191),(3.064-.336*j,1.883-.253*j,.047),GOLD,.018)
    hero = Player(p,(0,-.964,.654),1.136,GREEN,0)
    hero.greet(cheer=True)
    from scenery import shrub
    for side in (-1,1):
        shrub(p,side*1.35,.657,1.18)
        shrub(p,side*2.166,.558,.82)
    hero.top.cylinder((0,-.339,.418),.12,.038,GOLD,.018,X,24)
    for f,t in frames(1):
        seconds = ((3*t/tau+.5)%1-.5)*2
        # A quarter second to spring, half a second aloft, then a soft landing.
        jump = max(0, .318-4.905*seconds**2)
        crouch = max(0,1-abs(abs(seconds)-.389)/.172)**2
        hero.body.key(f,at=(0,-.964,.654+jump),rot=(0,0,.224*sin(t)))
        hero.root.key(f,at=(0,0,1.055-.161*crouch))
        for j,((upper,lower),(thigh,shin,foot)) in enumerate(zip(hero.arms,hero.legs)):
            side = j*2-1
            upper.key(f,rot=(-.247,-side*(1.917+.418*cos(3*t)-.476*crouch),0))
            lower.key(f,rot=(-.106,-side*.291,0))
            bend = .607*crouch**.5
            thigh.key(f,rot=(-bend-.39*jump,-side*.48*jump,0))
            shin.key(f,rot=(2*bend+j*1.78*jump,0,0))
            foot.key(f,rot=(-bend+.33*jump,0,0))
    # Every strip has independent tumble and is invisible at its wrap.
    for j in range(34):
        paper = Part('Paper ribbon',p)
        paper.box((0,0,0),(.163,.029,.092),[RED,GOLD,GREEN,BLUE,IVORY][j%5],.01,seg=1)
        a = j*2.399
        for f,t in frames(2):
            u = (j/34+t/tau*2)%1
            k = max(.001,min(1,u*7-.266,(1-u)*7-.266))
            paper.key(f,at=(2.618*cos(a)+.328*sin(t*4+j),1.344*sin(a)-.397,4.59-u*4.4),
                      rot=(a+t*4,a*2+t*3,t*2),scale=k)
    return dict(focus=1.664,width=9.6,azimuth=.175)


def archivio():
    from math import tau, cos, sin, pi
    from random import Random
    from actors import GOLD, IVORY, GREEN, LEATHER, DARK
    from scenery import WOOD, candle
    from model import Part, frames, X
    rng = Random(31)
    p = stage('The archive',grass=False)
    p.cylinder((0,-.339,.054),2.441,.062,RED,n=48)
    p.cylinder((0,-.339,.087),2.263,.043,GOLD,n=48)
    p.cylinder((0,-.339,.114),2.195,.044,'922C39',n=48)
    for i in (-1,0,1):
        shelf = Part('Shelves',p,(i*2.045,1.71-i*i*.854,.062),(0,0,-i*.542))
        h = 4.12-i*i*.654
        shelf.box((0,.192,h/2),(2.157,.205,h),LEATHER)
        shelf.box((0,0,h),(2.377,.893,.194),WOOD)
        shelf.box((0,0,h-.151),(2.248,.77,.13),GOLD)
        for side in (-1,1):
            shelf.box((side*1.014,0,h/2),(.155,.761,h),WOOD,.031)
        for row in range(4):
            z = .156+row*(h-.416)/4
            shelf.box((0,-.033,z),(2.061,.769,.095),WOOD,.022)
            for k in range(9):
                x = (k-4)*.201
                height = (h-.48)*rng.uniform(.128,.214)
                ink = rng.choice([RED,'117264',DARK,'E4803F',BLUE,'763A3F','DB9233'])
                shelf.box((x,-.087,z+height/2+.033),(.195,.44,height),ink,.021,seg=1)
                for offset in (.16,.857):
                    shelf.box((x,-.311,z+height*offset+.037),(.174,.011,.035),GOLD,0)
    for i in (-1,1):
        volume(p,(i*2.652,-1.053,.052),i*.25,BLUE if i==1 else GREEN,1.21)
        volume(p,(i*2.61,-1.077,.324),i*-.07,RED)
        candle(p,i*2.56,-1.049,.541,1.151)
    volume(p,(0,.246,.13),.18,LEATHER,1.952)
    volume(p,(0,.139,.588),-.154,RED,1.712)
    owl(p,(0,0,.987),1.713)
    book = Part('Open book',p,(0,-1.61,.426),(.367,0,0))
    book.cylinder((0,0,0),.142,1.53,LEATHER,.012,X)
    for side in (-1,1):
        cover = Part('Gilt cover',book)
        cover.box((side*.753,0,0),(1.54,1.566,.138),LEATHER,.043)
        cover.box((side*.747,0,.066),(1.514,1.527,.043),GOLD,.015)
        cover.box((side*.736,0,.156),(1.437,1.47,.177),IVORY,.043)
        for j in range(7):
            cover.box((side*.757,.488-j*.16,.249),(rng.uniform(.69,1.04),.028,.009),WOOD,0)
        for f,t in frames(2):
            cover.key(f,rot=(0,-side*(.138+.532*max(0,cos(t-.814))**9),0))
    for j in range(3):
        page = Part('Page turn',book,(0,0,.249))
        page.box((.68,0,0),(1.365,1.447,.018),IVORY,.007,seg=1)
        for k in range(7):
            page.box((.676,.48-k*.16,0),(rng.uniform(.73,1.015),.027,.023),WOOD,0)
        for f,t in frames(1):
            u = (t/tau+j/3+.135)%1
            arc = min(1,max(0,(u-.321)/.323))
            visibility = max(.001,min(1,(u-.321)*25,(.642-u)*25))
            opening = .152+.532*max(0,cos(t-.814))**9
            angle = opening+(pi-2*opening)*(.5-.5*cos(pi*arc))
            page.key(f,rot=(0,-angle,0),scale=(visibility,visibility,1))
    return dict(focus=1.69,width=9.6,azimuth=.19)
