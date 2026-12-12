"""Plant linked oaks, pines and cypresses off the mapped streets and blocks."""
from collections import defaultdict
from math import cos, sin, tau
from random import Random

import bpy
import numpy as np

from gardens import oak, pine, spire
from model import Part, paint
from paving import path
from terrain import CENTRE


def clearance(town):
    """Mark the streets, buildings and open plazas on a one-metre grid."""
    grid = np.zeros((2161,2161), dtype=bool)

    def raster(points, half=None):
        outline = np.array(path(points))-CENTRE+1080
        margin = 1+(half or 0)
        x0,y0 = np.floor(outline.min(axis=0)-margin).astype(int)
        x1,y1 = np.ceil(outline.max(axis=0)+margin).astype(int)
        view = grid[y0:y1+1,x0:x1+1]
        x,y = np.ogrid[x0:x1+1,y0:y1+1]
        x,y = x.T,y.T
        mask = np.zeros_like(view)
        ends = outline[1:] if half else np.roll(outline,-1,axis=0)
        for (u,v),(a,b) in zip(outline,ends):
            dx,dy = a-u,b-v
            if half:
                t = np.clip(((x-u)*dx+(y-v)*dy)/max(.001,dx*dx+dy*dy),0,1)
                mask |= (x-u-dx*t)**2+(y-v-dy*t)**2 <= half*half
            elif dy:
                mask ^= ((y>v) != (y>b)) & (x < u+(y-v)*dx/dy)
        view |= mask

    for building in town['buildings']:
        raster(building['p'])
    for square in town['squares']:
        raster(square)
    for road in town['roads']:
        raster(road['p'],road['w']*.62)
    return grid


def groves(town, ridge):
    rng = Random(737)
    grid = clearance(town)
    trees = np.zeros_like(grid)
    beds = defaultdict(list)

    def plant(x, y, kind, size):
        col, row = round(x)-CENTRE[0]+1080, round(y)-CENTRE[1]+1080
        reach = (1 if kind == spire else 3)+size
        r = round(reach)
        if grid[row-r:row+r+1,col-r:col+r+1].any():
            return
        # Let adjoining tree crowns overlap into a continuous canopy.
        if trees[row, col]:
            return
        trees[row-r:row+r+1,col-r:col+r+1] = True
        beds[kind, size].append((x,y))

    # Break up the hillside with irregular clusters and a few larger parks.
    # Planting choices are illustrative, unlike the mapped street outlines.
    for _ in range(435):
        u,v = rng.uniform(-780,780), rng.uniform(-545,545)
        cx,cy = CENTRE[0]+.766*u-.643*v, CENTRE[1]+.643*u+.766*v
        radius = rng.uniform(14,62)
        common = rng.choice((oak,pine,oak,pine,spire))
        for _ in range(rng.randint(17,92)):
            direction = rng.random()*tau
            d = rng.random()**.5*radius
            kind = common if rng.random() < .72 else rng.choice((oak,pine,spire))
            plant(cx+d*cos(direction),cy+d*sin(direction),kind,rng.choice((1,1.3,1.6,1.9)))
    for cx,cy,radius in [(-770,-745,57),(-305,-260,60),(-430,-321,67),(-68,-69,45)]:
        for _ in range(435):
            x,y = rng.gauss(cx,radius*.7),rng.gauss(cy,radius*.7)
            plant(x,y,rng.choice((oak,oak,pine,spire)),rng.choice((1,1.3,1.6)))

    # Blender vertex instancing keeps the many trees editable as twelve meshes.
    for (kind, size), positions in beds.items():
        name = f'{kind.__name__.title()} • {size:.1f}'
        x,y = np.array(positions).T
        points = bpy.data.meshes.new(name)
        points.from_pydata(list(zip(x, y, ridge.height(x, y)-.3)), [], [])
        cloud = bpy.data.objects.new(name, points)
        bpy.context.collection.objects.link(cloud)
        cloud.instance_type = 'VERTS'
        tree = Part(kind.__name__.title(), rot=(0,0,rng.random()*tau), scale=(size*1.35, size*1.35, size*1.1))
        kind(tree)
        # Warm, smaller crowns break up larger stands of blue-green evergreens.
        tint = {1:'D6992C', 1.3:'BDC14A', 1.6:'7DA756', 1.9:'45947A'}[size]
        if kind == pine:
            tint = {1:'8AB353', 1.3:'287D65', 1.6:'598643', 1.9:'35665C'}[size]
        if kind != spire:
            for i, leaf in enumerate(tree.colors):
                if leaf[1] > leaf[0]:
                    level = min(1.,leaf[1]*1.6)
                    tree.colors[i] = tuple(.32*a+.68*level*b for a,b in zip(leaf,paint(tint)))
        tree.obj.parent = cloud
    print('Garden instances:', sum(map(len, beds.values())), flush=True)
