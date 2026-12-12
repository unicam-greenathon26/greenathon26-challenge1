"""Lime plaster walls and pitched clay roofs from the town footprints."""
from math import atan2, hypot, pi
from random import Random

import numpy as np

from coppi import eave_coordinates
from model import Part
from paving import path, tiles
from relief_sites import SITES
from scenery import arch

PLASTER = ('F6D6A7', 'E5AD77', 'FFEBBF', 'F3B183', 'F4C398', 'FBDFB5')
CLAY = ('BB502F', 'D56639', 'BA583D', 'D4784F', 'A44C39', 'CA5633', 'E38250')


def roof(points, height):
    """Raise each tile's corners in proportion to distance from the eaves."""
    nodes, faces, lookup = [], [], {}
    for triangle in tiles(points, 2.45):
        face = []
        for v in triangle:
            xy = (round(v.x, 4), round(v.y, 4))
            if xy not in lookup:
                lookup[xy] = len(nodes)
                nodes.append(xy)
            face.append(lookup[xy])
        faces.append(face)
    vertices = np.array(nodes)
    edges = np.array(points)
    delta = np.roll(edges, -1, axis=0) - edges
    d = vertices[:, None] - edges
    t = np.clip(np.sum(d*delta, axis=2)/np.maximum(.0001, (delta*delta).sum(axis=1)), 0, 1)
    closest = np.sqrt(((d-t[..., None]*delta)**2).sum(axis=2).min(axis=1))
    return np.column_stack((vertices, height+np.minimum(4, closest*.48))), faces


def blocks(town, ridge):
    walls = Part('Plasterwork')
    terra = Part('Terracotta', finish='Roman clay')
    coordinates = []
    details = Part('Shutters and chimneys')
    rng = Random(1450)
    trim = Random(155)
    for building in town['buildings']:
        # Two footprints have bespoke geometry. The portico is mapped
        # separately at the front of the main San Venanzio nave.
        if building.get('mark') == 'rocca' or [24.31, 1.82] in building['p']:
            continue
        points = path(building['p'])
        heights = ridge.height(*np.array(points).T)
        # Each cornice is level even when streets rise past the building.
        top = max(heights.max()+3, heights.mean()+building['h']*1.17)
        if building.get('mark') == 'santamaria':
            top -= 4  # leave the terracotta pediment clear of the nave
        count = len(points)
        sides = [(i, (i+1)%count, (i+1)%count+count, i+count) for i in range(count)]
        # Keep normals pointing outwards regardless of OSM winding.
        sign = sum(x*b-y*a for (x,y),(a,b) in zip(points, points[1:]+points[:1]))
        if sign < 0:
            sides = [face[::-1] for face in sides]

        def course(part, lo, hi, colour):
            part.add([(x,y,z) for z in (lo,hi) for x,y in points], sides, colour)

        course(walls, heights.min()-3, top-.8, PLASTER[building['k']])
        course(walls, top-.8, top-.5, 'FFE6BB')
        colour = rng.choice(CLAY)
        course(walls, top-.5, top, colour)
        pitched, faces = roof(points, top)
        terra.add(pitched, faces, colour)
        coordinates.append(eave_coordinates(np.array(points), pitched[np.array(faces), :2]))

        if not building.get('mark') and rng.random() < .73:
            x,y,z = pitched[np.argmax(pitched[:,2])]
            details.box((x,y,z+.45), (1.45,1.45,2.4), 'FED19F', 0)
            details.box((x,y,z+1.73), (1.9,1.9,.45), '884539', 0)
        if building.get('mark') in ('basilica','santamaria') or [-349.34,149.74] in building['p']:
            clerestory(points, top, sign)
            continue
        panes = rng.choice(('78513D', '59614B', '415757', '876348'))
        for i, (x, y) in enumerate(points):
            a, b = points[(i+1)%count]
            length = hypot(a-x, b-y)
            windows = int(length/4.2)
            angle = atan2(b-y, a-x)
            door = trim.randrange(windows) if length > 7 else -1
            near = any(hypot((x+a)*.5-u,(y+b)*.5+z)<94 for u,z in SITES.values())
            for j in range(windows):
                t = (j+.5)/windows
                u, v = x+t*(a-x), y+t*(b-y)
                ground = heights[i]*(1-t) + heights[(i+1)%count]*t
                levels = int((top-ground)/3.65)
                for level in range(levels):
                    h = top-2.7-level*3.65
                    def trim_box(z, size, colour, offset=0):
                        details.box((u+offset*(a-x)/length, v+offset*(b-y)/length, z),
                                    size, colour, 0, rot=(0,0,angle))
                    if not near:
                        trim_box(h, (1.45,.25,1.98), panes)
                        continue
                    if j == door and level == levels-1:
                        h = ground+.68
                        trim_box(h, (2.34,.4,4.76), 'E6B689')
                        trim_box(h, (1.89,.51,4.27), '754734')
                        trim_box(h+.12, (.072,.54,3.98), '4E302A')
                        trim_box(h+2.42, (2.6,.8,.24), 'FFE2B5')
                        continue
                    trim_box(h, (1.37,.23,1.95), '493E37')
                    trim_box(h, (1.12,.28,1.71), 'DCA85B' if trim.random() < .08 else '3F5359')
                    trim_box(h, (.082,.29,1.73), 'D8BF94')
                    trim_box(h+.32, (1.12,.3,.077), 'D8BF94')
                    trim_box(h-1.05, (1.92,.74,.205), 'FFE1B7')
                    if length/windows > 3.2 and trim.random()<.78:
                        for side in (-1,1):
                            trim_box(h, (.54,.31,1.91), panes, .985*side)
    return terra.obj.data, coordinates


def clerestory(points, top, area):
    """High arched lights in the church walls in place of domestic windows."""
    for (x,y),(a,b) in zip(points,points[1:]+points[:1]):
        width = hypot(a-x,b-y)
        bays = int(width/6)
        if not bays:
            continue
        angle = atan2(b-y,a-x) + (pi if area<0 else 0)
        flank = Part('Clerestory',at=((a+x)/2,(b+y)/2,top),rot=(0,0,angle))
        flank.box((0,-.08,-1.37), (width,.61,.43), 'FFE7B7', .045)
        for i in range(bays):
            u = width*((i+.5)/bays-.5)
            arch(flank,u,-.11,-7.2,2.52,4.76,'324F5A','FFE8C5')
            flank.box((u,-.18,-4.87), (.14,.21,4.64), 'CD9669', 0)
            for h in (-5.85,-4.09):
                flank.box((u,-.18,h), (2.43,.21,.15), 'CD9669', 0)
            flank.box((u,-.18,-7.42), (3.17,.77,.39), 'FFF3D1', .045)
            if i:
                pilaster = u-width/(2*bays)
                flank.box((pilaster,-.23,-7.25), (1.1,.69,12.17), 'EEC599', .06)
                flank.box((pilaster,-.29,-1.88), (1.33,.79,.43), 'FFE9C0', .045)
