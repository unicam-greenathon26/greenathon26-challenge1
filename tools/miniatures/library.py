"""A carved, three-sided oak bookcase for the reading scene."""
from math import pi
from random import Random

from actors import BROWN, GOLD, IVORY, LEATHER
from model import Part
from scenery import WOOD

BINDINGS = ('AE2C37','0F635C','162D47','AA4C29','1D5397','75333D','BE6C28','4E3634')
CORNICE = '76422D'


def volumes(case, rng, z, space, amount):
    """Fit differently sized bindings exactly to the shelf between its posts."""
    weights = [rng.uniform(.69,1.3) for _ in range(amount)]
    pitch = 1.832/sum(weights)
    left = -.916
    colour = None
    for i,weight in enumerate(weights):
        w = weight*pitch-.008
        x = left+.5*weight*pitch
        left += weight*pitch
        h = space*min(.87,rng.uniform(.39,.66)+weight*.19)
        d = rng.uniform(.357,.442)
        y = .062-d
        colour = rng.choice([c for c in BINDINGS if c!=colour])
        case.box((x,y+.5*d,z+.5*h),(w,d,h),colour,.022,seg=1)
        # Exposed deckle, two raised bands and a foil stamp.
        case.box((x,y+.55*d,z+h),(w-.038,.78*d,.004),IVORY,0)
        for offset in (.123,.862):
            case.box((x,y-.002,z+h*offset),(w-.024,.015,.022),GOLD,.005,seg=1)
        mark = z+h*.637
        if i%3==0:
            case.box((x,y-.003,mark),(w-.029,.009,h*.236),BROWN,0)
            for k in (-1,0,1):
                case.box((x,y-.01,mark+.027*k),((.61-.134*abs(k))*w,.006,.008),GOLD,0)
        elif i%3==1:
            a = min(w*.47,.075)
            case.box((x,y-.003,mark),(a,.013,a),GOLD,0,(0,pi/4,0))
            case.box((x,y-.01,mark),(a*.558,.005,a*.558),colour,0,(0,pi/4,0))
        else:
            case.box((x,y-.004,z+h*.775),(.53*w,.01,.012),GOLD,0)


def shelves(stage):
    rng = Random(31)
    for i in (-1,0,1):
        case = Part('Shelves',stage,(i*2.37,2.038-i*i*.69,.136),(0,0,-i*.53))
        h = 4.12-i*i*.654
        pitch = (h-.416)/4
        case.box((0,.192,h/2),(2.157,.205,h),LEATHER)
        # A low plinth seats the back of the case on the stone beyond the rug.
        case.box((0,-.021,.031),(2.246,.816,.234),CORNICE,.023)
        case.box((0,-.036,.123),(2.284,.834,.094),WOOD,.019)
        case.box((0,0,h),(2.377,.893,.194),WOOD)
        case.box((0,0,h-.107),(2.301,.833,.051),GOLD,.018)
        case.box((0,0,h-.165),(2.248,.77,.081),CORNICE,.017)
        for side in (-1,1):
            x = side*1.014
            case.box((x,0,h/2),(.155,.761,h),WOOD,.031)
            case.box((x,-.379,h/2),(.055,.016,h-.599),CORNICE,.008)
            for level in (.277,h-.272):
                case.box((x,-.041,level),(.191,.786,.077),GOLD,.016)
                case.box((x,-.382,level),(.117,.127,.121),CORNICE,.011,(0,pi/4,0))
                case.oval((x,-.444,level),(.046,.018,.046),GOLD,n=12)
        for row in range(4):
            z = .156+row*pitch
            case.box((0,-.033,z),(2.061,.769,.095),WOOD,.022)
            case.box((0,-.417,z),(1.862,.012,.021),CORNICE,.006)
            volumes(case,rng,z+.0475,pitch-.095,rng.randint(8,10))
