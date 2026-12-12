"""Fountain study. Nine streams fall from the bronze bowl at the Rocca."""
from math import atan2, cos, hypot, sin, sqrt, tau

import numpy as np
from mathutils import Vector

from films import FPS
from model import Part, frames, linear, paint


OUTLETS = 9
RIM, RING = .486, .652
MOUTH, SURFACE = .887, .196
FALL = 17
# The physical dimensions are those of the larger film set. The tabletop
# is a scale copy that keeps the same timing.
SCALE = 3.27
G = 9.81/SCALE
DURATION = FALL/FPS
RADIAL = (RING-RIM)/DURATION
UP = (SURFACE-MOUTH)/DURATION + .5*G*DURATION


def advance(t):
    return RIM+RADIAL*t, MOUTH+(UP-.5*G*t)*t


def stagger(i):
    return (5*i+i//3)%8


def spout(basin, i):
    angle = tau*i/OUTLETS

    def point(r,z):
        return r*cos(angle),r*sin(angle),z

    # Tilt each outlet along the tangent of the stream.
    basin.stick(point(.395,MOUTH-.091*UP/RADIAL),point(RIM,MOUTH),.042,'B67C41',12)
    basin.stick(point(RIM-.023,MOUTH-.023*UP/RADIAL),point(RIM,MOUTH),.051,'DB9F52',14)
    arc,radii = [],[]
    inlet = hypot(RADIAL,UP)
    for j in range(25):
        t = DURATION*j/24
        arc.append(point(*advance(t)))
        # Cross-section times speed is constant along a steady jet.
        radii.append(.024*sqrt(inlet/hypot(RADIAL,UP-G*t)))
    basin.line(arc,radii,'59C9CE',9)
    for j in range(3):
        drop = Part('Cascade',basin)
        drop.oval((0,0,0),(.016,.016,.027),'CBFAE9',n=9)
        for f,_ in frames(1):
            # Hide the return from pool to outlet. Moving about its own
            # centre keeps a drop on the stream as it changes size.
            age = (f-1-stagger(i)-j*8)%FPS
            t = min(age,FALL+1)/FPS
            size = max(.0001,min(1,age/3,FALL+1-age))
            r,z = advance(t)
            drop.key(f,at=point(r,z),rot=(0,-atan2(RADIAL,G*t-UP),angle),scale=size)
        linear([drop])


class Ripples(Part):
    """Emit a travelling wave from each impact using a pair of shape keys."""
    def __init__(self,base):
        super().__init__('Ripples',base)
        segments = 144
        self.points.append(Vector((0,0,SURFACE)))
        for row in range(1,34):
            r = .845*row/33
            for i in range(segments):
                a = tau*i/segments
                self.points.append(Vector((r*cos(a),r*sin(a),SURFACE)))
                k = i+1+(row-1)*segments
                q = k+1 if i+1<segments else k+1-segments
                self.faces.append((k,q,0) if row==1 else (k,q,q-segments,k-segments))
        self.glaze()

    def glaze(self):
        # The shallow rim and the aerated patches under each spout are lighter.
        x,y,_ = np.asarray(self.points).T
        reach = np.hypot(x,y)
        d = np.minimum.reduce([np.hypot(x-RING*cos(tau*i/OUTLETS),y-RING*sin(tau*i/OUTLETS))
                               for i in range(OUTLETS)])
        flecks = np.sin(33*x+15*y)*np.cos(21*y-17*x)
        mix = np.clip(.14+.138*flecks+.45*np.exp(-124*d*d)+.38*(reach/.845)**6,0,1)
        deep = np.array(paint('188DA1'))
        light = np.array(paint('87EAD9'))
        self.colors.extend(map(tuple,deep+mix[:,None]*(light-deep)))

    def build(self):
        super().build()
        self.obj.shape_key_add(name='Still water')
        xyz = np.asarray(self.points)
        x,y,_ = xyz.T
        wave = np.zeros(len(x),dtype=complex)
        for i in range(OUTLETS):
            a = tau*i/OUTLETS
            d = np.hypot(x-RING*cos(a),y-RING*sin(a))
            phase = d/.129+(FALL+stagger(i))/8
            wave += .012*np.exp(-7*d+1j*tau*phase)
        # Taper the displacement near the pedestal and stone rim.
        r = np.hypot(x,y)
        wave *= np.clip((.845-r)/.045,0,1)*np.clip((r-.277)/.11,0,1)
        for name,displacement,oscillator in [('Crests',wave.real,cos),('Troughs',wave.imag,sin)]:
            surface = self.obj.shape_key_add(name=name)
            surface.slider_min = -1
            lifted = xyz.copy()
            lifted[:,2] += displacement
            surface.data.foreach_set('co',lifted.astype('f').ravel())
            for f,_ in frames(1):
                surface.value = oscillator(tau*(f-1)/8)
                surface.keyframe_insert(data_path='value',frame=f)


def return_splash(basin, i):
    """Small beads leave the surface as the lower crest reaches the centre."""
    a = tau*i/OUTLETS
    halo = Part('Spindrift',basin)
    for k in range(5):
        d = a+k*tau/5
        r = 1+.17*sin(a*7+k*1.76)
        halo.oval((r*cos(d),r*sin(d),0),(.116,.116,.01+.004*cos(k*7+a)),
                  'C8F6E6' if k%2 else '86DDD4',n=7)
    for f,_ in frames(1):
        age = (f-1-stagger(i)-FALL)%8
        u = age/7
        r = .024+.096*u
        z = SURFACE+.5*G*(7/FPS)**2*u*(1-u)
        # Reset the radius while the beads are below the surface.
        if age in (0,7):
            z -= .028
        halo.key(f,at=(RING*cos(a),RING*sin(a),z),scale=(r,r,1))
    linear([halo])


def spring(basin):
    """Rise into a crown and separate into short arcs over the upper basin."""
    jet = Part('Jet',basin,(0,0,.965))
    jet.turn((0,0,0),[(0,.063),(.028,.038),(.051,.031),(.167,.024),
                     (.214,.034),(.252,.024),(.293,.043),(.323,.026),(.348,.009)],
             '88DEDF',18,pleat=.15)
    for f,t in frames(2):
        jet.key(f,rot=(.041*sin(7*t),.048*sin(11*t),t*3),
                scale=(1,1,.97+.075*sin(9*t)+.06*cos(15*t)))
    linear([jet])
    for i in range(6):
        group = Part('Spindrift',basin)
        for k in range(4):
            a = tau*(i/6+k/4)
            r = .9+.15*sin(7*k+i)
            group.oval((r*cos(a),r*sin(a),0),(.067,.067,.017),'C2F6F1',n=8)
        span = 15+i%3
        start = 1.197
        for f,_ in frames(1):
            t = (f-1-4*i)%FPS
            u = min(1,t/span)
            z = start+(.97-start)*u+.5*G*(span/FPS)**2*u*(1-u)
            r = .013+(.157+.054*cos(i*2))*u
            if t==span:
                z = .96
            hidden = t==0 or t>span
            group.key(f,at=(0,0,z),scale=.0001 if hidden else (r,r,.23 if t==span else 1))
        linear([group])


def falls(basin):
    spring(basin)
    Ripples(basin)
    basin.line([(.866*cos(tau*i/64),.866*sin(tau*i/64),.187)
                for i in range(65)],.026,'E6B079',9)
    for i in range(OUTLETS):
        spout(basin,i)
        return_splash(basin,i)
