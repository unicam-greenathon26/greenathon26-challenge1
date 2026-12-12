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


def grains(pigeons, ground, f):
    """Check all six actual bill contacts and the support under toes and grain."""
    from doves import FIRST, PAVING
    for i,(feet,head) in enumerate(pigeons):
        if f == 1:
            for x,y,z in feet.xyz:
                if z > PAVING+.003:
                    continue
                point = ground.geometry().ray_cast(Vector((x,y,z)),Vector((0,0,-1)),.003)[0]
                if point is None or abs(point.z-PAVING)>.0001:
                    raise ValueError(f'{feet.obj.name}: foot or kernel over a paving joint')
        # The three flat caps on the kernels sit .024 above the local feet.
        cap = feet.obj.location.z+.024*feet.obj.scale.z
        gap = head.lo[2]-cap
        if gap<.0004:
            raise ValueError(f'{head.obj.name} crosses a kernel at {f:g}')
        if (f-1-FIRST[i])%64:
            continue
        tip = head.xyz[head.xyz[:,2].argmin()]
        kernel = [p for p in feet.xyz if abs(p[2]-cap)<.00001
                  and (p[0]-tip[0])**2+(p[1]-tip[1])**2<.012**2]
        if gap>.0006 or len(kernel)!=10:
            raise ValueError(f'{head.obj.name}: off target at {f:g}')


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
    if site=='duomo':
        def item(name):
            return next(m for m in stage if m.obj.name==name)
        pairs = [(item('Piccione'+s),item('Colombino'+s)) for s in ('','.001')]
        stones = item('PiazzaCavour')
        checks.extend((head,feet) for feet,head in pairs)
    previous = {}
    held = 0
    worst = 0
    for f in steps(scene,4,192):
        for s in meshes:
            s.pose(graph)
        if site=='duomo':
            grains(pairs,stones,f)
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
