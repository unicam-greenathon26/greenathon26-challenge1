"""Lime plaster walls and pitched clay roofs from the town footprints."""
from math import atan2, hypot
from random import Random

import numpy as np

from model import Part
from paving import path, tiles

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
    terra = Part('Terracotta')
    details = Part('Shutters and chimneys')
    rng = Random(1450)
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
        course(terra, top-.5, top, colour)
        pitched, faces = roof(points, top)
        terra.add(pitched, faces, colour)

        if not building.get('mark') and rng.random() < .73:
            x,y,z = pitched[np.argmax(pitched[:,2])]
            details.box((x,y,z+.45), (1.45,1.45,2.4), 'FED19F', 0)
            details.box((x,y,z+1.73), (1.9,1.9,.45), '884539', 0)
        panes = rng.choice(('78513D', '59614B', '415757', '876348'))
        for i, (x, y) in enumerate(points):
            a, b = points[(i+1)%count]
            length = hypot(a-x, b-y)
            windows = int(length/4.2)
            angle = atan2(b-y, a-x)
            for j in range(windows):
                t = (j+.5)/windows
                u, v = x+t*(a-x), y+t*(b-y)
                ground = heights[i]*(1-t) + heights[(i+1)%count]*t
                for level in range(int((top-ground)/3.65)):
                    details.box((u, v, top-2.7-level*3.65), (1.45,.25,1.98),
                                panes, 0, rot=(0,0,angle))
