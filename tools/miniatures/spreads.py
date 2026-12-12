"""Front-facing picture book. Three quiet holds give Cycles fallback spreads."""
from math import cos, sin, radians
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))

from cinema import device
from finishes import mark_finishes
from folio import HEIGHT, bind, illuminate
from model import Part, reset, finish, parts
from studio import studio
from workshop import dress

SPREADS = {'Camerino':1, 'Vigilia':33, 'Pip':69}


def picture_book():
    sc = reset(6)
    bind(Part('Open book',at=(0,0,-HEIGHT)))
    finish(0)
    mark_finishes(parts)
    illuminate(parts)
    studio(sc, width=3.48, focus=.05, macro=True)
    camera = sc.camera
    centre = Vector((0,0,.05))
    pitch = radians(75)
    camera.data.lens = 62
    distance = 3.48*camera.data.lens/36
    camera.location = centre+distance*Vector((0,-cos(pitch),sin(pitch)))
    camera.rotation_euler = (centre-camera.location).to_track_quat('-Z','Y').to_euler()
    sc.render.resolution_x,sc.render.resolution_y = 1440,880
    for name,frame in SPREADS.items():
        sc.timeline_markers.new(name,frame=frame)
    return sc


if __name__ == '__main__':
    folder = HERE/'renders'
    folder.mkdir(exist_ok=True)
    scene = picture_book()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/'spreads.blend'),compress=True)
    dress(scene)
    device(scene,'--metal' in sys.argv)
    scene.cycles.samples = 64
    scene.cycles.adaptive_threshold = .012
    for i,frame in enumerate(SPREADS.values(),1):
        scene.frame_set(frame)
        scene.render.filepath = str(folder/f'spread-{i}.png')
        bpy.ops.render.render(write_still=True)
