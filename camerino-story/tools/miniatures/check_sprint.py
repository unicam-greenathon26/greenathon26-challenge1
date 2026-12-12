"""Audit the street footfalls on the same subdivided soles used for the film."""
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from check_performance import Surface, actors, steps
from cinema import closeups
from films import FPS, SHOT_FRAMES, STRIDES, stagger, strikes
from footrace import CYCLE, STANCE
from model import reset, finish, parts
from race_day import CARPET, LINE, course, sole_edges


def check():
    scene = reset(SHOT_FRAMES//FPS)
    course()
    finish(0)
    actors(scene,'sprint',[Surface(p) for p in parts if p.points])
    sole_edges()
    closeups(scene)
    track = next(p for p in parts if p.obj.name=='Traguardo')
    boots = [p.obj for p in parts if p.obj.name.startswith('Boot')]
    if len(boots)!=6:
        raise ValueError('Three runners expected')
    for boot in boots:
        modifier = boot.modifiers['Close-up finish']
        modifier.levels = modifier.render_levels
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    carpet = BVHTree.FromPolygons(track.points,track.faces)
    soles = []
    for boot in boots:
        mesh = boot.evaluated_get(graph).data
        points = np.array([v.co for v in mesh.vertices])
        faces = [tuple(p.vertices) for p in mesh.polygons]
        soles.append((points,faces))

    low,high,slide = 1,0,0
    rest = {}
    for f in steps(scene,16):
        for j,(boot,(points,faces)) in enumerate(zip(boots,soles)):
            lane = j//2-1
            age = CYCLE*(((f-1)*STRIDES/SHOT_FRAMES+stagger(lane)+.5*(j%2))%1)
            m = np.array(boot.matrix_world)
            v = points @ m[:3,:3].T + m[:3,3]
            gap = v[:,2].min()-CARPET
            low = min(low,gap)
            if abs(m[1,3]-LINE)<.75 and gap<.02:
                if BVHTree.FromPolygons(v.tolist(),faces).overlap(carpet):
                    raise ValueError(f'{boot.name} through finish stripe at {f:g}')
            if age>STANCE:
                rest.pop(boot,None)
                continue
            high = max(high,gap)
            toe = (boot.matrix_world @ Vector((0,-.303,-.162))).xy
            slide = max(slide,(toe-rest.setdefault(boot,toe)).length)
    if low<.0004 or high>.0015 or slide>.0002:
        raise ValueError(f'ground clearance {low} to {high}, slide {slide}')

    cues = 0
    for lane in (-1,0,1):
        for t in strikes(lane):
            frame = t*FPS
            scene.frame_set(int(frame)+1,subframe=frame-int(frame))
            heights = []
            for j in (2*(lane+1),2*(lane+1)+1):
                m = np.array(boots[j].matrix_world)
                heights.append((soles[j][0] @ m[2,:3] + m[2,3]).min()-CARPET)
            if min(heights)>.0015 or max(heights)<.05:
                raise ValueError(f'mistimed step on lane {lane} at {t:g} s')
            cues += 1
    print(f'sprint: {cues} sound cues, maximum toe drift {slide*1000:.3f} mm',flush=True)
