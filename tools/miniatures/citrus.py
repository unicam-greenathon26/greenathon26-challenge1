"""An imagined group of potted oranges in the Palazzo Ducale courtyard."""
from math import cos, sin, tau

from model import Part

COBALT = '24558E'
CREAM = 'FFF2D4'
HONEY = 'FFB433'


def pot(parent,x,y):
    # This painted frieze has its own glaze. The soil, trunk and foliage
    # will move independently of the turned ceramic.
    vase = Part('Citrus',parent,(x,y,.09),scale=.54,finish='Enamel')
    vase.turn((0,0,0),[(0,.254),(.02,.295),(.067,.292),(.098,.25),(.143,.259),
                        (.218,.337),(.278,.367),(.363,.381),(.412,.378),
                        (.489,.347),(.51,.32),(.579,.314)],CREAM,32)
    for z,r,h,col in [(.044,.297,.032,COBALT),(.134,.274,.021,HONEY),
                      (.238,.365,.027,HONEY),(.43,.384,.029,HONEY),(.513,.334,.054,COBALT)]:
        vase.cylinder((0,0,z),r,h,col,.008,n=32)
    vase.turn((0,0,0),[(.241,.358),(.266,.369),(.34,.389),(.384,.392),
                        (.421,.383)],COBALT,32)
    for j in range(16):
        a = tau*j/16
        # The diamond follows the belly of the pot.
        def point(dx,z,r):
            b = a+dx*tau/32
            return r*sin(b),-r*cos(b),z
        vase.add([point(-.82,.338,.389),point(0,.271,.375),point(.82,.338,.389),
                  point(0,.402,.391),point(0,.341,.398)],
                 [(k,(k+1)%4,4) for k in range(4)],CREAM)
        vase.oval(point(0,.343,.397),(.021,.013,.028),HONEY,(0,0,a),n=6)
    vase.turn((0,0,0),[(.543,.322),(.568,.401),(.613,.41),(.637,.396),
                       (.641,.333),(.609,.309)],'E17C39',32)
    vase.cylinder((0,0,.596),.413,.022,HONEY,.006,n=32)
    for side in (-1,1):
        vase.line([(side*dx,0,z) for dx,z in [
            (.339,.222),(.416,.253),(.469,.31),(.49,.414),
            (.48,.501),(.43,.534),(.313,.53)]],.039,COBALT,9)
    return vase
