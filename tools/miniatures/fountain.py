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
        self.colors.extend([paint('329BA7')]*len(self.points))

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
        # Taper the displacement near the foot of the statue and stone rim.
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


def falls(basin):
    Ripples(basin)
    basin.line([(.866*cos(tau*i/64),.866*sin(tau*i/64),.187)
                for i in range(65)],.026,'E6B079',9)
    for i in range(OUTLETS):
        spout(basin,i)
