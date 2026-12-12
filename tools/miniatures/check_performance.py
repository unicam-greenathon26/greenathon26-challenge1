"""Check the Palio choreography on the authored Blender meshes before rendering."""
from itertools import combinations
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))

import chapters
from films import FPS, PALIO, SHOT_FRAMES
from model import finish, parts, reset

# Overlaps at the pivots are part of the design of the jointed figures.
JOINTS = (
    {'Drumstick','Cuff'}, {'Boot','Knee'}, {'Hip','Knee'}, {'Doublet','Hip'},
    {'Balance','Hip'}, {'Balance','Doublet'}, {'Balance','Knee'}, {'Balance','Boot'},
    {'Smile','Brows'}, {'Smile','Grin'}, {'Smile','Blink'},
    {'Doublet','Sleeve'}, {'Doublet','Smile'}, {'Ostrich plume','Smile'}, {'Cuff','Sleeve'},
)
FIGURES = {'Festival guest','Pip','Bonfire','Open book'}
EFFECTS = {'Flicker','Ember','Paper ribbon','Travelling stones'}


def title(obj):
    return obj.name.split('.')[0]


def owner(obj):
    while obj and title(obj) not in FIGURES:
        obj = obj.parent
    return obj


class Surface:
    """Transform the original vertices, taking deformed positions from the rig."""
    def __init__(self, part):
        self.obj = part.obj
        self.name = title(self.obj)
        self.owner = owner(self.obj)
        self.faces = part.faces
        self.points = np.asarray(part.points,dtype='f')
        self.rigged = hasattr(part,'rig')
        self.fixed = not part.mobile
        self.xyz = None

    def pose(self, graph):
        if self.fixed and self.xyz is not None:
            return
        if self.rigged:
            evaluated = self.obj.evaluated_get(graph)
            evaluated.data.vertices.foreach_get('co',self.points.ravel())
        matrix = np.array(self.obj.matrix_world)
        self.xyz = self.points @ matrix[:3,:3].T + matrix[:3,3]
        self.lo,self.hi = self.xyz.min(0),self.xyz.max(0)
        self.tree = None

    def geometry(self):
        if self.tree is None:
            self.tree = BVHTree.FromPolygons(self.xyz.tolist(),self.faces)
        return self.tree

    def check(self, other, where):
        if (self.lo>other.hi).any() or (self.hi<other.lo).any():
            return
        if self.geometry().overlap(other.geometry()):
            raise ValueError(f'{where}: {self.obj.name} crosses {other.obj.name}')


def independent(a,b):
    if a.owner != b.owner:
        # The lower edge of each cover rests inside the slot on the stand.
        return {a.name,b.name} != {'Gilt cover','The archive'}
    if not a.owner:
        return False
    if title(a.owner)=='Festival guest':
        return {a.name,b.name} not in JOINTS
    if title(a.owner)=='Open book':
        return a.rigged or b.rigged
    return False


def steps(scene, divisions=1, length=SHOT_FRAMES):
    for k in range(length*divisions):
        frame,frac = divmod(k,divisions)
        scene.frame_set(frame+1,subframe=frac/divisions)
        yield 1+k/divisions


def actors(scene, name, objects):
    graph = bpy.context.evaluated_depsgraph_get()
    pairs = [(a,b) for a,b in combinations(objects,2) if independent(a,b)]
    bodies = {body for pair in pairs for body in pair}
    for f in steps(scene):
        for body in bodies:
            body.pose(graph)
        for a,b in pairs:
            a.check(b,f'{name} frame {f:g}')
    print(f'{name}: checked {len(pairs)} pairs over {SHOT_FRAMES} poses',flush=True)


def slats(scene):
    from track import LAPS, ROWS
    road = [Surface(p) for p in parts if title(p.obj)=='Travelling stones']
    if len(road)!=ROWS or SHOT_FRAMES%LAPS:
        raise ValueError('Incomplete road or nonintegral loop')
    graph = bpy.context.evaluated_depsgraph_get()
    samples = 8
    for f in steps(scene,samples,SHOT_FRAMES//LAPS):
        for row in road:
            row.pose(graph)
        for i,row in enumerate(road):
            row.check(road[i-1],f'roller turn at frame {f:g}')
    print(f'road: {ROWS*samples*SHOT_FRAMES//LAPS} adjacent pairs clear',flush=True)


def check(name):
    scene = reset(SHOT_FRAMES//FPS)
    getattr(chapters,name)()
    finish(0)
    objects = [Surface(p) for p in parts if p.points and title(p.obj) not in EFFECTS]
    actors(scene,name,objects)
    if name=='corsa':
        slats(scene)


if __name__ == '__main__':
    shots = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    for shot in shots or PALIO.shots:
        if shot not in PALIO.shots:
            raise ValueError(shot)
        check(shot)
