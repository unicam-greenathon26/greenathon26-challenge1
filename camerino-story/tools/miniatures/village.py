"""Buildings, terracotta roofs and planted slopes for the flight film.

Local stage coordinates use metres. Each featured façade faces negative Y.
Background homes and hills are composed for the camera, not surveyed.
"""
from math import atan, cos, sin, pi, tau, hypot
from random import Random

import bpy
from mathutils import Vector

from clay_roof import gutters, tiles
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


def pitched_roof(p, w, d, h, shade, detail, rng, eaves, chimney):
    """Two sloping tiled faces. Carry the ridges slightly over the soffit."""
    step = d*.5+.32
    rise = d*.19
    angle = atan(rise/step)
    length = hypot(step,rise)
    left,right = eaves
    span = w+left+right
    centre = (right-left)/2
    p.box((centre,d*.5,h-.097),(span,d+.47,.22),OAK,.035,seg=1)
    for side in (-1,1):
        p.box((centre,d*.5+side*step*.5,h+rise*.5),(span,length,.186),shade,
              .024,(-side*angle,0,0),seg=1)
    # Fill the two gables at the ends of the ridge.
    for s in (-1,1):
        p.cut([(-d*.5,0),(d*.5,0),(0,rise)],0,.066,'DA8D5B',
              (s*(w*.5-.028),d*.5,h),(0,0,pi/2))
    if detail:
        tiles(p,span,centre,d,h,shade,step,rise)
        gutters(p,span,centre,d,h,step)
    # Chimneys with open sides below their caps.
    for j in range(1+(w>12)):
        x = w*(rng.uniform(-.347,.347) if chimney is None or j else chimney)
        y = d*(.282+.46*j)
        p.box((x,y,h+rise-.013),(.632,.693,1.63),'C5774B',.02)
        p.box((x,y,h+rise+.714),(.774,.772,.147),STONE,.032)
        if detail:
            base = h+rise*(1-abs(y-d/2)/step)
            p.box((x,y,base+.181),(.881,1.083,.112),'9A543D',.024,((1-2*j)*angle,0,0))
            p.box((x,y,h+rise+.514),(.689,.741,.082),'E19355',.02)
            for k in range(4):
                p.box((x+(-1)**k*.169,y-.354,h+rise-.072+.146*k),(.261,.031,.099),
                      'D8824F' if k%3 else 'B25F3E',.011,seg=1)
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

    def house(self, x, y, bays, floors, yaw=0, depth=6.9, base=0, detail=True,
              eaves=(.37,.37), chimney=None):
        rng = self.rng
        width = bays*3.26
        height = 3.6+3.1*floors
        paintwork = rng.choice(PLASTER)
        wall = Part('Casa', at=(x,y,base), rot=(0,0,yaw))
        wall.box((0,depth/2,height/2-.49),(width,depth,height+.98),paintwork,.026,seg=1)
        pitched_roof(wall, width, depth, height, rng.choice(TILES), detail, rng, eaves, chimney)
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

    def hillside(self, rear=29, sides=32):
        """Continue the streets into a belt of gardens and tile roofs."""
        rng = self.rng

        def elevation(x,y):
            r = max(0, y-rear, abs(x)-sides)
            return -.41 - .143*r + min(1,r*.057)*(
                2.67*sin(.107*x+.066*y)-3.5*cos(.149*y+.031*x))

        hill = Part('Hill')
        count = 68
        for j in range(50):
            for i in range(count):
                x,y = (i-count/2)*3, (j-15)*3
                height = elevation(x,y)
                hill.points.append(Vector((x,y,height)))
                color = ['86A158','98AD64','A9B854','A3B15D'][rng.randrange(4)]
                hill.colors.append(paint(color))
                if i and j:
                    k = i+j*count
                    hill.faces.append((k-count-1,k-count,k,k-1))
        for k in range(4):
            for i in range(-7,7):
                x = (i+.5*(k%2))*10.66+rng.uniform(-.91,.91)
                y = rear+10.5*k+rng.uniform(-1.6,1.3)
                if rng.random() < .22:
                    continue
                self.house(x,y,rng.choice((2,2,3)),rng.choice((1,1,2,2,3)),
                           rng.uniform(-.31,.27),5.83,elevation(x,y)-1.12,False)
        for i in range(615):
            x = rng.uniform(-86,86)
            y = rng.uniform(-36,83)
            if y < rear-4.1 and abs(x) < sides:
                continue
            tree = rng.choice((gardens.pine, gardens.oak, gardens.oak, gardens.spire))
            altitude = elevation(x,y)
            self.instance(tree,(x,y,altitude-.31),rng.random()*tau,rng.uniform(.78,1.73))

    def flank(self, side, x, front, row):
        """Stitch a series of houses along the left or right side of a square."""
        y = front
        for i,(bays,floors,gap) in enumerate(row):
            run = bays*3.26
            # Only overhang a gap or a lower neighbour. A shared party
            # wall must not carry two sets of tiles at the same height.
            before = .37 if not i or row[i-1][2] or floors>row[i-1][1] else 0
            after = .37 if gap or i==len(row)-1 or floors>row[i+1][1] else 0
            eaves = (after,before) if side>0 else (before,after)
            self.house(side*x,y+run/2,bays,floors,-side*pi/2,eaves=eaves)
            y += run+gap

    def avenue(self, x, y, count, spacing, size=1):
        for i in range(count):
            at = (x,y+i*spacing,0)
            self.instance(standard_tree,at,self.rng.random()*tau,self.rng.uniform(.91,1.09)*size)
            self.instance(bouquet,(x-.51,y+i*spacing-.68,0),self.rng.random()*tau,.85*size)


def paving(center=(0,-6), size=(62,74)):
    Part('Travertine',at=(*center,-.21),finish='Paving').box((0,0,0),(*size,.42),'E4CBA8',0)


def compass(center,radius,step=0):
    """Eight pairs of stone points surrounded by rings of terra cotta."""
    star = Part('Rosa dei venti',at=(*center,0),scale=(radius,radius,1))
    star.cylinder((0,0,-.013),1,.033,'AC5F41',.004,n=128)
    star.cylinder((0,0,.001),.839,.024,'F3D28F',.003,n=128)
    star.cylinder((0,0,.01),.81,.026,'DC9C66',.002,n=128)
    for i in range(64):
        t = i*tau/64
        star.box((.92*cos(t),.92*sin(t),.009),(.112,.081,.013),
                 'F8D997' if i%2 else 'DC925B',.004,(0,0,t),seg=1)
    for i in range(16):
        t = i*tau/16
        end = .593 if i%2 else .805
        for sign, tone in [(-1,'AD5740'),(1,'FFF1BB')]:
            side = t+sign*tau/32
            triangle = [(0,0),(end*cos(t),end*sin(t)),(.265*cos(side),.265*sin(side))]
            star.cut(triangle[::sign],0,.018,tone,(0,0,.02),(-pi/2,0,0))
    star.cylinder((0,0,.023),.161,.025,'A86138',.002,n=48)
    star.cylinder((0,0,.029),.139,.021,'FFDE86',.002,n=48)
    if step:
        # A low curb and almost flush tesserae under the musicians' feet.
        # Preserve the order of the colours within a millimetre of the rim.
        star.cylinder((0,0,-step/2),.999,step,'AC5F41',0,n=128)
        for v in star.points:
            if v.z > 0:
                v.z *= .02
        star.obj.location.z = step


def porcelain(scene):
    """Physical joints in the square, a dull glaze on the miniatures, distant haze."""
    from cinema import lighting
    lighting(scene,'flight')
    for layer, power in [('Haze',.84),('Paving',0)]:
        if layer not in bpy.data.materials:
            continue
        tree = surface(layer).node_tree
        shader = tree.nodes.get('Principled BSDF')
        if power:
            colors = shader.inputs['Base Color'].links[0].from_socket
            tree.links.new(colors,shader.inputs['Emission Color'])
            shader.inputs['Emission Strength'].default_value = power
            continue
        coordinates = tree.nodes.new('ShaderNodeTexCoord')
        coordinates.location = (-1070,365)
        texture = tree.nodes.new('ShaderNodeTexBrick')
        texture.location = (-816,316)
        tree.links.new(coordinates.outputs['Object'],texture.inputs['Vector'])
        for label, color in [('Color1','E9D1AC'),('Color2','D8B58D'),('Mortar','AF8865')]:
            texture.inputs[label].default_value = (*paint(color),1)
        for label, value in [('Scale',1),('Mortar Size',.006),('Mortar Smooth',.96),
                             ('Brick Width',.734),('Row Height',.407)]:
            texture.inputs[label].default_value = value
        bump = tree.nodes.new('ShaderNodeBump')
        bump.location = (-484,0)
        bump.invert = True
        bump.inputs['Strength'].default_value = .51
        bump.inputs['Distance'].default_value = .004
        tree.links.new(texture.outputs['Fac'],bump.inputs['Height'])
        tree.links.new(bump.outputs['Normal'],shader.inputs['Normal'])
        tree.links.new(texture.outputs['Color'],shader.inputs['Base Color'])
