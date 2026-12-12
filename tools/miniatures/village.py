"""Buildings, terracotta roofs and planted slopes for the flight film.

Local stage coordinates use metres. Each featured façade faces negative Y.
Background homes and hills are composed for the camera, not surveyed.
"""
from math import atan, cos, sin, pi, tau, hypot
from random import Random

import bpy
from mathutils import Vector

import facades
import gardens
from model import Part, paint, surface
from piazza import pot, orange, bouquet, bench, lantern
from scenery import cypress

PLASTER = ['DF9967','FFDF9C','F3BD80','CE8257','E5AD77','FAD69C','F5C59A']
TILES = ['B75938','CA623F','DE754E','B04E31','D46D43']
STONE = 'F6DAA6'
OAK = '75402E'


def standard_tree(p):
    pot(p, 1.43)
    cypress(p, 0, 0, 5.41)


def pitched_roof(p, w, d, h, shade, detail, rng):
    """Two sloping tiled faces. Carry the ridges slightly over the soffit."""
    step = d*.5+.32
    rise = d*.19
    angle = atan(rise/step)
    length = hypot(step,rise)
    p.box((0,d*.5,h-.097),(w+.53,d+.47,.22),OAK,.035,seg=1)
    for side in (-1,1):
        p.box((0,d*.5+side*step*.5,h+rise*.5),(w+.74,length,.186),shade,
              .024,(-side*angle,0,0),seg=1)
    # Fill the two gables at the ends of the ridge.
    for s in (-1,1):
        p.cut([(-d*.5,0),(d*.5,0),(0,rise)],0,.066,'DA8D5B',
              (s*(w*.5-.028),d*.5,h),(0,0,pi/2))
    if detail:
        p.stick((-w*.5-.38,d*.5,h+rise+.09), (w*.5+.38,d*.5,h+rise+.09),
                .133,'E99452',9)
        count = round((w+.7)/.294)
        for k in range(count):
            x = (w+.734)*((k+.5)/count-.5)
            for s in (-1,1):
                tone = rng.choice(TILES)
                p.stick((x,d*.5,h+rise+.087), (x,d*.5+s*step,h+.085),.075,tone,7)
        for side in (-1,1):
            for j in range(1,11):
                y = d*.5 + side*j*step/11
                z = h+rise*(1-j/11)+.093
                p.box((0,y,z),(w+.736,.047,.046),rng.choice(TILES),.008,seg=1)
    # Chimneys with open sides below their caps.
    for j in range(1+(w>12)):
        x = w*rng.uniform(-.347,.347)
        y = d*(.282+.46*j)
        p.box((x,y,h+rise-.013),(.632,.693,1.63),'C5774B',.02)
        p.box((x,y,h+rise+.714),(.774,.772,.147),STONE,.032)
        if detail:
            for a,b in ((1,1),(-1,1),(1,-1),(-1,-1)):
                p.box((x+.227*a,y+.261*b,h+rise+.92),(.12,.12,.294),shade,.01)
            p.box((x,y,h+rise+1.116),(.812,.82,.127),shade,.03)


class Street:
    """One editable mesh per recurring design, linked into many placements."""
    def __init__(self, seed):
        self.rng = Random(seed)
        self.sources = {}

    def instance(self, build, at, yaw=0, size=1, parent=None, *options):
        key = (build, *options)
        template = self.sources.get(key)
        if template is None:
            part = Part(build.__name__.title())
            build(part, *options)
            ob = self.sources[key] = part.obj
        else:
            ob = bpy.data.objects.new(template.name, template.data)
            bpy.context.scene.collection.objects.link(ob)
        ob.parent = parent.obj if parent else None
        ob.location = at
        ob.rotation_euler = (0,0,yaw)
        ob.scale = (size,)*3 if isinstance(size,(float,int)) else size
        return ob

    def house(self, x, y, bays, floors, yaw=0, depth=6.9, base=0, detail=True):
        rng = self.rng
        width = bays*3.26
        height = 3.6+3.1*floors
        paintwork = rng.choice(PLASTER)
        wall = Part('Casa', at=(x,y,base), rot=(0,0,yaw))
        wall.box((0,depth/2,height/2-.49),(width,depth,height+.98),paintwork,.026,seg=1)
        pitched_roof(wall, width, depth, height, rng.choice(TILES), detail, rng)
        if not detail:
            for k in range(bays):
                a = ((k+.5)/bays-.5)*width
                for j in range(floors+1):
                    wall.box((a,-.026,1.39+3.18*j),(1.2,.121,1.77),'52453E',0)
            return
        for z, cornice in [(3.6,False),(height-.168,True)]:
            self.instance(facades.ledge,(0,0,z),0,(width,1,1),wall,cornice)
        tone = rng.choice(['406457','4E685C','5B4738','54747A',None])
        for k in range(bays):
            a = ((k+.5)/bays-.5)*width
            self.instance(facades.opening,(a,0,0),0,1,wall,k%2==0)
            if k%3 == 1:
                self.instance(facades.sconce,(a-1.63,0,3.8),0,.87,wall)
            for j in range(floors):
                z = 5.13+j*3.1
                closed = bool(tone) and rng.random()<.22
                self.instance(facades.upstairs,(a,0,z),0,1,wall,tone,closed)
                if not closed and not j and rng.random()<.49:
                    self.instance(facades.balcony,(a,0,z-.965),0,1,wall)
        for s in (-1,1):
            self.instance(facades.pier,(s*(width/2-.343),0,0),0,1,wall)
            for j in range(floors):
                self.instance(facades.upstairs,(s*width/2,depth*.53,5.13+j*3.1),
                              s*pi/2,1,wall,tone,False)
        return wall
