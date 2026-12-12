"""Drape the streets of the OSM snapshot across the model's sloping surface."""
from math import ceil, cos, hypot, sin, tau

import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

from model import Part


def path(points):
    return [(x, -z) for x, z in points]


def tiles(points, size):
    """Refine the longest edges, preserving the boundary even in concave courtyards."""
    def split(a, b, c):
        p, q, r = max(((a,b,c), (b,c,a), (c,a,b)),
                      key=lambda tri: (tri[0]-tri[1]).length_squared)
        if (p-q).length > size:
            mid = (p+q)*.5
            yield from split(p, mid, r)
            yield from split(mid, q, r)
        else:
            yield (a, b, c) if (b-a).cross(c-a).z > 0 else (a, c, b)

    ring = [Vector((x, y, 0)) for x, y in points]
    for a,b,c in tessellate_polygon([ring]):
        yield from split(ring[a], ring[b], ring[c])


def paving(town, ridge):
    streets = Part('Alleys and streets')
    squares = Part('Piazzas')
    # Treat paving as pigment on the model. The overlapped round joins
    # should receive sunlight and tree shadows without shading one another.
    for layer in (streets, squares):
        layer.obj.visible_shadow = False
        layer.obj.visible_diffuse = False
        layer.obj.visible_glossy = False

    def drape(part, xy, faces, lift, colour):
        x, y = np.array(xy).T
        z = ridge.height(x, y)
        part.add(list(zip(x, y, z + lift)), faces, colour)

    for road in town['roads']:
        line = path(road['p'])
        half = road['w']*.62
        material = 'D3B384' if road['steps'] else 'F5DEB0' if half > 2.45 else 'E4CCA3'
        # Overlap the joins with round limestone caps. Keep each interval
        # short enough that a ribbon follows the surface even on a steep hill.
        xy, faces = [], []
        for x, y in line:
            faces.append(tuple(range(len(xy), len(xy)+10)))
            xy.extend((x+half*cos(i*tau/10), y+half*sin(i*tau/10)) for i in range(10))
        for (x, y), (a, b) in zip(line, line[1:]):
            dx, dy = a-x, b-y
            length = hypot(dx, dy)
            if length < .01:
                continue
            count = ceil(length / (1.3 if road['steps'] else 4.5))
            nx, ny = -dy*half/length, dx*half/length
            for i in range(count+1):
                u, v = x + dx*i/count, y + dy*i/count
                k = len(xy)
                xy.extend(((u-nx, v-ny), (u+nx, v+ny)))
                if i:
                    faces.append((k-2, k, k+1, k-1))
        drape(streets, xy, faces, .29, material)

    for boundary in town['squares']:
        xy, faces = [], []
        for triangle in tiles(path(boundary), 8):
            k = len(xy)
            xy.extend(point.xy for point in triangle)
            faces.append((k, k+1, k+2))
        drape(squares, xy, faces, .44, 'FFE9BC')
