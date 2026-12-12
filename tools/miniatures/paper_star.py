"""One little compass star leaves the binding and traces the red ink path."""
from math import cos, sin, tau

from mathutils import Vector

from binding import STOPS, line_y
from model import Part, frames
from paper_fold import ease
from paper_pip import pulse
from paper_light import emission, point



FLIGHT = [
    (1,0,-.653,.433),(15,0,-.653,.433),(25,-.186,-.729,.625),
    (31,-.76,-1.272,.613),(37,-1.106,-1.26,.938),
    (46,-.686,-.841,1.421),(53,-.147,-.262,1.614),
    (61,-.312,-.186,1.311),(68,-.796,-.297,1.479),
    (77,-1.26,-.471,1.131),(84,-.918,-.431,.893),
    (92,-.34,-.53,1.298),(100,.53,-.576,1.008),
    (108,1.13,-.756,.552),
]
for j,x in enumerate(reversed(STOPS)):
    flight = 115+j*9
    FLIGHT.append((flight,x,line_y(x),.229))
    if j+1<len(STOPS):
        FLIGHT.append((flight+4,x-.176,line_y(x-.176),.417-.029*j))
FLIGHT.extend([(158,-1.199,-.777,.756),(166,-.83,-.544,1.27),
               (174,-.487,-.324,1.153),(182,-.46,-.269,1.023),
               (192,-.494,-.279,1.092),(193,-.495,-.279,1.092)])


def trace(frame):
    """Time-weighted cubic tangents keep the direction continuous at each knot."""
    frame = min(193,max(1,frame))
    i = next(i for i in range(len(FLIGHT)-1) if frame<=FLIGHT[i+1][0])
    def pos(k):
        return Vector(FLIGHT[k][1:])
    def tangent(k):
        a,b = max(0,k-1),min(k+1,len(FLIGHT)-1)
        return (pos(b)-pos(a))/(FLIGHT[b][0]-FLIGHT[a][0])
    span = FLIGHT[i+1][0]-FLIGHT[i][0]
    t = (frame-FLIGHT[i][0])/span
    return (pos(i).lerp(pos(i+1),ease(t)) +
            span*(t*(1-t)**2*tangent(i)-t*t*(1-t)*tangent(i+1)))


def sparkle(p):
    """A faceted rose with four long and four short rays."""
    points = [(0,-.214,0),(0,.214,0)]
    faces = []
    for i in range(16):
        r = 1 if not i%4 else .457 if not i%2 else .214
        points.append((r*sin(tau*i/16),0,r*cos(tau*i/16)))
        j,k = i+2,(i+1)%16+2
        faces.extend([(0,k,j),(1,j,k)])
    p.add(points,faces,'FFBA40')


def guide_star(desk,scale):
    hero = Part('Guiding star',desk,finish='Star')
    sparkle(hero)
    hero.obj.visible_shadow = False
    hero.obj.visible_diffuse = False
    emission('Star',12)
    glint = point('Starlight','FFAB3D',0,.034,(0,0,0))
    for f,t in frames(1):
        radius = .079+.0095*sin(t*9)-.039*ease((f-100)/14)*(1-ease((f-151)/17))
        amount = ease((f-10)/11)
        hero.key(f,at=trace(f),rot=(-.408,.152*cos(t*6),.132*sin(t*5)),
                 scale=max(.00001,radius*amount))
        glint.location = trace(f)*scale
        glint.keyframe_insert(data_path='location',frame=f)
        glint.data.energy = .069*amount*(radius/.079)**2
        glint.data.keyframe_insert(data_path='energy',frame=f)


def wake(desk):
    """Short-lived sparks retain the star's earlier positions as they drift up."""
    emission('Honey',7.8)
    for i in range(1,15):
        p = Part('Spark',desk,finish='Honey')
        p.obj.visible_shadow = False
        p.obj.visible_diffuse = False
        if i%4==0:
            sparkle(p)
        else:
            p.oval((0,0,0),1,'FF982B' if i%2 else 'FFCE61',n=8)
        lifetime = i/15
        lag = .543*i
        for f,t in frames(1):
            motion = trace(f-lag)-trace(f)
            size = (.017 if i%4 else .035)*(1-lifetime)**.626
            size *= ease((f-12-lag)/11)*ease(motion.length/(.093*lag))
            # The turning board displaces the oldest flecks upward at takeoff.
            lift = .181*pulse(f,23,33,38,47)
            pos = trace(f-lag)+lifetime*Vector((.064*cos(i*17+t*4),
                -.032,lift+.081+.051*cos(i*9+t*5)))
            p.key(f,at=pos,rot=(-.41,.4*sin(i+t*6),0),scale=max(.00001,size))


def motes(desk):
    """Flecks of gilt rise over the open pages in small, irregular groups."""
    from random import Random
    rng = Random(53)
    for i in range(38):
        x,y = rng.uniform(-1.429,1.362),rng.uniform(-1.001,-.628)
        start = rng.uniform(78,182)
        mode = i%9==0
        size = rng.uniform(.018,.034) if mode else rng.uniform(.005,.011)
        life = rng.uniform(51,109)
        drift = rng.uniform(-.258,.258)
        p = Part('Mote',desk,finish='Honey')
        p.obj.visible_shadow = False
        p.obj.visible_diffuse = False
        if mode:
            sparkle(p)
        else:
            p.oval((0,0,0),1,'FFB833' if i%2 else 'FF8C16',n=8)
        for f,t in frames(3):
            u = (f-start)/life
            gain = pulse(u,0,.261,.543,1)*(.758+.242*cos(8*t+i*3))
            pos = (x+u*drift+.04*sin(t*4+i),y+.036*cos(t*3+i),.233+1.22*ease(u))
            p.key(f,at=pos,rot=(-.41,.2*sin(t*3+i),0),scale=max(.00001,size*gain))
