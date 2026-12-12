"""Verify the flight cameras and the owl's mesh clearance before rendering."""
from pathlib import Path
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))

from aerial import DURATION
from flight import SHOTS
from model import reset, finish


def mobile(obj):
    while obj:
        if obj.animation_data:
            return True
        obj = obj.parent
    return False


def bounds(obj):
    matrix = obj.matrix_world
    corners = [matrix @ Vector(corner) for corner in obj.bound_box]
    return tuple((min(a),max(a)) for a in zip(*corners))


def overlap(a,b):
    return not any(x>v or y<u for (x,y),(u,v) in zip(a,b))


def mesh(obj):
    matrix = obj.matrix_world
    return BVHTree.FromPolygons([matrix @ v.co for v in obj.data.vertices],
                                [tuple(p.vertices) for p in obj.data.polygons])


def check(name):
    """Use the authored meshes before optional render-only smoothing."""
    scene = reset(4)
    SHOTS[name](scene)
    finish(0)
    scene.render.resolution_x,scene.render.resolution_y = 1920,1080
    head = scene.objects['Owl gaze']
    bird = list(scene.objects['Perch'].children_recursive)
    toes = [o for o in bird if o.name.startswith('Grip')]
    if len(toes)!=2:
        raise ValueError(f'{name}: missing feet')
    graph = bpy.context.evaluated_depsgraph_get()
    obstacles = [o for o in scene.objects if o.type=='MESH' and o.data.vertices and o not in bird]
    fixed = [(o,bounds(o)) for o in obstacles if not mobile(o)]
    moving = [o for o in obstacles if mobile(o)]
    static_meshes = {}
    contacts = 0
    for frame in range(1,DURATION+1):
        scene.frame_set(frame)
        where = f'{name} frame {frame}'
        camera = scene.camera
        target = head.matrix_world.translation
        x,y,z = world_to_camera_view(scene,camera,target)
        if z <= 0 or not (.05 < x < .95 and .05 < y < .95):
            raise ValueError(f'{where}: lost Pip ({x}, {y}, {z})')
        origin = camera.matrix_world.translation
        direction = target-origin
        length = direction.length
        ray = tuple((min(u,v),max(u,v)) for u,v in zip(origin,target))
        pieces = {o:bounds(o.evaluated_get(graph)) for o in bird}
        span = tuple((min(lo for lo,hi in v), max(hi for lo,hi in v)) for v in zip(*pieces.values()))
        pose = {}
        def geometry(o):
            cache = pose if mobile(o) else static_meshes
            if o not in cache:
                cache[o] = mesh(o.evaluated_get(graph))
            return cache[o]

        touched = set()
        for o,box in fixed+[(o,bounds(o.evaluated_get(graph))) for o in moving]:
            if overlap(ray,box) and geometry(o).ray_cast(origin,direction,length)[0] is not None:
                raise ValueError(f'{where}: camera blocked by {o.name}')
            if overlap(span,box):
                for part,b in pieces.items():
                    if overlap(b,box) and geometry(part).overlap(geometry(o)):
                        touched.add((part.name,o.name))
        if touched:
            raise ValueError(f'{where}: collision {touched}')
        if name=='departure' and frame<=38 or name=='landing' and frame>=117:
            support = geometry(scene.objects['Parchment' if name=='departure' else 'Bound volume'])
            for foot in toes:
                posed = foot.evaluated_get(graph)
                gap = min(support.find_nearest(posed.matrix_world @ v.co)[3]
                          for v in posed.data.vertices)
                if gap<.0001 or gap>.0007:
                    raise ValueError(f'{where}: {foot.name} is {gap*1000:.3f} mm off the perch')
            contacts += 1
    print(f'{name}: {DURATION} clear frames, {contacts} perched',flush=True)
    if name in ('departure','courtyard','race'):
        import check_festival
        check_festival.check(scene,name)


if __name__ == '__main__':
    import check_chimes
    import check_sprint
    check_chimes.check(concert=False)
    check_chimes.check(concert=True)
    check_sprint.check()
    for reel in SHOTS:
        check(reel)
