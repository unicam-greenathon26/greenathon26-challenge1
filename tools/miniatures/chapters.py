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
