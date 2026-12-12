"""Layered terracotta pans, tapered covers and ridge caps for the flight film."""
from math import atan, cos, hypot, pi, sin
from random import Random

import bpy
import numpy as np

from model import paint, surface


def half_roof(width, length, tint):
    """One reusable slope of overlapping pans and tapered cover tiles."""
    name = f'Coppi {width:.3f}x{length:.3f} {tint}'
    if mesh := bpy.data.meshes.get(name):
        return mesh
    columns = round(width/.257)
    rows = round(length/.37)
    dx = width/columns
    pitch = length/rows
    rng = Random(name)
    points,faces,colours,smooth = [],[],[],[]
    base = np.array(paint(tint))

    def tile(x,start,end,profile):
        # The uphill end fits under the next course. Each lip sits
        # two centimetres proud, so a real shadow follows the edge.
        n = len(points)
        count = len(profile)
        cap = count>4
        for y,span,rise in [(start,.073,.105),(end,.092,.127)]:
            for u,v in profile:
                points.append((x+(span*u if cap else u),y,rise+(span*v if cap else v)))
        hue = rng.choice(('B9502C','E48552','CD6541','AC482C','E7A270'))
        glaze = base*.53+np.array(paint(hue))*.47
        colours.extend([(*glaze,1)]*(count*2))
        for i in range(count):
            a,b = n+i,n+(i+1)%count
            faces.append((a,b,b+count,a+count))
            smooth.append(cap and i not in (count//2-1,count-1))
        for j in range(count//2-1):
            a,b = n+j,n+count-1-j
            faces.extend([(a,b,b-1,a+1),(a+count,a+1+count,b-1+count,b+count)])
            smooth.extend([False,False])

    crown = [(-cos(i*pi/8),.9*sin(i*pi/8)) for i in range(9)]
    cover = crown+[(u*.84,v*.83) for u,v in reversed(crown)]
    pan = [(-dx/2,0),(dx/2,0),(dx/2,-.018),(-dx/2,-.018)]
    for row in range(rows):
        start,end = pitch*row-.065,pitch*(row+1)+.019
        for col in range(columns):
            x = dx*(col+.5-columns/2)
            tile(x,start,end,pan)
            if col:
                tile(x-.5*dx,start,end+.011,cover)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points,[],faces)
    mesh.update()
    mesh.materials.append(surface('Paint'))
    channel = mesh.color_attributes.new(name='Glaze',type='FLOAT_COLOR',domain='POINT')
    channel.data.foreach_set('color',np.asarray(colours,dtype='f').ravel())
    mesh.polygons.foreach_set('use_smooth',np.asarray(smooth,dtype=bool))
    return mesh


def tiles(parent, width, centre, depth, height, tint, step, rise):
    length = hypot(step,rise)
    run = half_roof(width,length,tint)
    slope = atan(rise/step)
    for yaw in (0,pi):
        face = bpy.data.objects.new('Coppi',run)
        bpy.context.scene.collection.objects.link(face)
        face.parent = parent.obj
        face.location = centre,depth/2,height+rise
        face.rotation_euler = -slope,0,yaw
    count = round(width/.402)
    pitch = width/count
    for j in range(count):
        x = centre+pitch*(j+.5-count/2)
        start = -pitch/2
        end = pitch/2+(.072 if j<count-1 else 0)
        parent.turn((x,depth/2,height+rise+.149),[(start,.149),(start+.012,.154),
                    (end-.01,.125),(end,.114)],'D97846' if j%3 else tint,12,(0,pi/2,0))


def gutters(parent, width, centre, depth, height, step):
    """Copper channels under both slopes, with a folded lip and short straps."""
    angles = [i*pi/10 for i in range(11)]
    section = [(.087*cos(t),-.088*sin(t)) for t in angles]
    section += [(.074*cos(t),-.074*sin(t)) for t in reversed(angles)]
    hooks = round(width/1.16)
    for side in (-1,1):
        y = depth/2+side*(step+.058)
        parent.cut(section,0,width,'865644',(centre,y,height+.024),(0,0,pi/2))
        edge = y+side*.082
        parent.stick((centre-width/2,edge,height+.022),(centre+width/2,edge,height+.022),
                     .014,'C58458',7)
        for k in range(hooks):
            x = centre+width*((k+.5)/hooks-.5)
            parent.line([(x,y+.089*cos(t),height+.025-.09*sin(t)) for t in angles],
                        .013,'B68053',6)


def sanctuary_tiles(church):
    """Reuse the film tiles in the swift close-up, in one batched mesh."""
    unit = .594
    width,run,rise = 2.204,1.732,.509
    slope = atan(rise/run)
    roof = half_roof(width/unit,hypot(run,rise)/unit,'CA633D')
    colour = roof.color_attributes['Glaze']
    points = [v.co*unit for v in roof.vertices]
    faces = [tuple(f.vertices) for f in roof.polygons]
    tints = [tuple(c.color[:3]) for c in colour.data]
    for side in (-1,1):
        church.add(points,faces,'CA633D',(0,.92,4.319),(-slope,0,side*pi/2))
        church.colors[-len(points):] = tints
        x = side*1.785
        # The folded copper lip is lower than the arched ends of the tiles.
        channel = [(.052*cos(t*pi/8),-.059*sin(t*pi/8)) for t in range(9)]
        channel += [(.044*cos(t*pi/8),-.051*sin(t*pi/8)) for t in reversed(range(9))]
        church.cut(channel,0,width,'874A34',(x,.92,3.825))
        church.stick((x+side*.052,-.183,3.825),(x+side*.052,2.025,3.825),.011,'CF8651',8)
        for k in range(4):
            y = .02+.602*k
            church.line([(x+.055*cos(t*pi/8),y,3.825-.063*sin(t*pi/8))
                         for t in range(9)],.012,'BB7547',7)
    for k in range(9):
        y = -.176+k*.244
        church.turn((0,y,4.41),[(0,.076),(.019,.084),(.238,.076),(.266,.071)],
                    'DA7542' if k%3 else 'F09463',12,(-pi/2,0,0))
