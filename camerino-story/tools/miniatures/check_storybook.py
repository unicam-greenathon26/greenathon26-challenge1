"""Check the pop-up shot in Blender before committing to a full Cycles render."""
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))

from model import parts
from storybook import build, LENGTH
from check_flight import mesh

FRAMED = ('Pip','Owl gaze','Flight feather','Primary feathers','Reading lamp',
          'Cover foil','Back board','Front board','Bookmark','Guiding star')


def check():
    scene = build()
    camera = scene.camera
    objects = [p.obj for p in parts if p.points]
    project = camera.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(),x=1920,y=1152)
    vertices = {p.obj:np.array([(*v,1) for v in p.points]).T for p in parts
                if p.obj.name.split('.')[0] in FRAMED}
    sparks = [o for o in objects if o.name.split('.')[0] in ('Guiding star','Spark')]
    rigid = {p.obj:BVHTree.FromPolygons(p.points,p.faces) for p in parts
             if p.points and p.obj not in sparks and not p.obj.name.startswith('Mote')}
    wings = [o for o in objects if o.name.startswith('Primary feathers')]
    edge = 1
    # Check the sparks between the numbered frames, including near the edge
    # of the fast-moving cover. Conservative spheres enclose the entire star.
    for i in range((LENGTH-1)*4+1):
        scene.frame_set(1+i//4,subframe=(i%4)/4)
        where = f'frame {1+i/4}'
        points = [(o.name,o.matrix_world.translation,max(o.matrix_world.to_scale()))
                  for o in sparks if o.scale.x>.0002]
        for obj,tree in rigid.items():
            inv = obj.matrix_world.inverted()
            stretch = max(inv.to_scale())
            for name,origin,radius in points:
                if tree.find_nearest(inv@origin,radius*stretch)[0] is None:
                    continue
                # A blinking eyelid squashes in local Z. Check the actual
                # world-space distance before accepting a broad-phase hit.
                if mesh(obj).find_nearest(origin,radius)[0] is not None:
                    raise ValueError(f'{where}: {name} too close to {obj.name}')
        if i%4:
            continue
        view = project@camera.matrix_world.inverted()
        for o,v in vertices.items():
            clip = np.asarray(view@o.matrix_world)@v
            if np.any(clip[3]<=0):
                raise ValueError(f'{where}: {o.name} behind camera')
            margin = .5-.5*np.abs(clip[:2]/clip[3]).max()
            if margin<.02:
                raise ValueError(f'{where}: {o.name} approaches frame edge')
            edge = min(edge,margin)
        perch = mesh(scene.objects['Bound volume'])
        if not perch.overlap(mesh(scene.objects['Pip'])):
            raise ValueError(f'{where}: feet not planted')
        head = mesh(scene.objects['Owl gaze'])
        for o in wings:
            w = mesh(o)
            if w.overlap(perch) or w.overlap(head):
                raise ValueError(f'{where}: {o.name} clips the book or head')
    print(f'{LENGTH} frames, {len(sparks)} spark paths, minimum margin {edge:.2%}')


if __name__ == '__main__':
    check()
