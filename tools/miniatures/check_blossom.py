"""Sample the palace butterfly at four instants per film frame in Blender."""
from itertools import combinations
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))

from check_performance import Surface, steps, title
from citrus import plant
from model import parts, reset, finish

# Only the petals, stem and insect's joints are intentionally embedded.
JOINTS = (
    {'Arancio','Orange blossom'}, {'Macaone','Tarsi'}, {'Macaone','Swallowtail'},
    {'Macaone','Proboscis'},
)


def inspect():
    scene = reset(8)
    plant(None,0,0,707,visitor=True)
    finish(0)
    graph = bpy.context.evaluated_depsgraph_get()
    garden = [Surface(p) for p in parts if p.points and title(p.obj) not in ('Soil','Citrus')]
    pairs = [(a,b) for a,b in combinations(garden,2) if {a.name,b.name} not in JOINTS]
    feet = [s for s in garden if s.name=='Tarsi']
    tube, = [s for s in garden if s.name=='Proboscis']
    flower = bpy.data.objects['Orange blossom']
    if len(feet)!=3 or sum(s.name=='Swallowtail' for s in garden)!=2:
        raise ValueError('Missing legs or wing')
    gaps = []
    for frame in steps(scene,4,192):
        for s in garden:
            s.pose(graph)
        for a,b in pairs:
            a.check(b,f'orange tree at frame {frame}')
        if 34<frame<151:
            continue
        inv = np.array(flower.matrix_world.inverted())

        def contact(world,limit):
            local = world@inv[:3,:3].T+inv[:3,3]
            x,y,z = local[local[:,2].argmin()]
            # The disk has a 7 mm rounded edge in flower space.
            gap = (z-.071)*flower.matrix_world.to_scale().z
            if x*x+y*y>.058**2 or not (0<gap<limit):
                raise ValueError(f'frame {frame}: missed the disk by {gap*1000:.3f} mm')
            gaps.append(gap)

        for pair in feet:
            for half in np.split(pair.xyz,2):
                contact(half,.00045)
        if frame<=11 or frame>=182:
            contact(tube.xyz,.00075)
    print(f'768 poses, {len(pairs)} pairs, {len(gaps)} contacts. '
          f'Gap {min(gaps)*1000:.3f} to {max(gaps)*1000:.3f} mm.')


if __name__ == '__main__':
    inspect()
