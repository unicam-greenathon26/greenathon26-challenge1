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
