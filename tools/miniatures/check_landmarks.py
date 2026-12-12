"""Evaluate the four interactive landmarks, including the hidden side of the orbit."""
from itertools import product
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))

from check_performance import Surface, steps, title
from landmarks import BUILDERS
from model import reset, finish, parts
from onlooker import glance


def child_of(obj,name):
    while obj:
        if title(obj)==name:
            return True
        obj = obj.parent
    return False


def inspect(site):
    scene = reset(8)
    BUILDERS[site]()
    finish(0)
    graph = bpy.context.evaluated_depsgraph_get()
    meshes = [Surface(part) for part in parts if part.points]
    bird = [s for s in meshes if child_of(s.obj,'Perch')]
    stage = [s for s in meshes if s not in bird]
    cover = scene.objects['Perch'].parent
    head = scene.objects['Owl gaze']
    beak = Vector((0,-1,0))
    eyes = [s for s in bird if s.name in ('Wink','Owl blink')]
    wings = [s for s in bird if s.name in ('Flight feather','Primary feathers')]
    feet = [s for s in bird if s.name=='Grip']
    swifts = [s for s in stage if child_of(s.obj,'Swift')]
    church = [s for s in stage if child_of(s.obj,'Santuario') or s.name=='SantaMariaInVia']
    checks = list(product(bird,stage))+list(product(eyes+feet,wings))+list(product(swifts,church))
    if len(eyes)!=4 or len(wings)!=4 or len(feet)!=2 or (site=='santamaria' and len(swifts)!=14):
        raise ValueError(f'{site}: missing joints')
    previous = {}
    held = 0
    worst = 0
    for f in steps(scene,4,192):
        for s in meshes:
            s.pose(graph)
        for a,b in checks:
            a.check(b,f'{site}, frame {f:g}')
        book = next(s for s in stage if s.obj==cover)
        for foot in feet:
            if site!='palazzo' or f<=53 or f>=135:
                gap = foot.lo[2]-book.hi[2]
                if not 0<gap<.0006:
                    raise ValueError(f'{site}, frame {f:g}: foot gap {gap}')
                worst = max(worst,gap)
        for swift in swifts:
            if swift.name!='Swift':
                continue
            pose = swift.obj.matrix_world
            last = previous.get(swift)
            if last:
                flight = (pose.translation-last).normalized()
                if (pose.to_quaternion()@beak).dot(flight)<.999:
                    raise ValueError(f'{site}: swift off course at {f:g}')
            previous[swift] = pose.translation.copy()
        if int(f)==f:
            amount,target = glance(site,f-1)
            if amount>.999999:
                held += 1
                ray = (target-head.matrix_world.translation).normalized()
                if ray.dot(head.matrix_world.to_quaternion()@beak)<.99999:
                    raise ValueError(f'{site}, frame {f:g}: missed gaze target')
    if held<24:
        raise ValueError(f'{site}: too few tracking frames')
    print(f'{site}: {len(checks)} pairs at 768 poses, {held} aligned gaze frames, '
          f'largest perched gap {1000*worst:.3f} mm',flush=True)


if __name__ == '__main__':
    for name in BUILDERS:
        inspect(name)
