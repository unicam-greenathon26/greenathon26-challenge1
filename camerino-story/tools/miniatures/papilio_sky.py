"""An orthographic study of a swallowtail taking off from the last letter."""
import argparse
import json
from math import atan2, cos, pi, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Euler, Quaternion, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))

from model import frames, reset, finish
from papilio import SOLE, anatomy, drink, ease, flutter, legs, proboscis, tuck
from studio import studio, light

FIELD = 2.44
TARGET = Vector((0,0,.187))


def flight(n):
    # First rise from the perch. Bank across the sky and fold the tips
    # back up as the feet meet the same point on the top of the letter.
    t = ease((n-43)/104)
    a = tau*t
    air = ease((n-43)/18)*ease((147-n)/18)
    x = .45*sin(a)-1.24*(1-cos(a))
    y = -.8*sin(a)
    z = (3.17+.24*sin(3.5*a))*sin(.5*a)+.25*sin(2*a)
    direction = atan2(.45*cos(a)-1.24*sin(a),.8*cos(a))
    # Lean into the turn. Stagger the body motions so the wings still
    # read as they cross the eye line on the smaller phone screens.
    bank = .55+.158*sin(2*a+.731)
    pitch = -.289-.18*cos(.5*a)+.125*sin(2*a+.761)
    moving = Euler((pitch,bank,direction)).to_quaternion()
    rest = Quaternion((0,0,1),1.132)
    return Vector((x,y,z)),rest.slerp(moving,air),air


def dance():
    body,wings = anatomy(at=(0,0,-SOLE))
    body.obj.rotation_mode = 'QUATERNION'
    pairs = legs(body)
    tube = proboscis(body)
    for f,t in frames(1):
        n = f-1
        at,q,air = flight(n)
        beat = ease((n-31)/16)*ease((160-n)/17)
        phase = 3*t+tau*16*min(1,max(0,(n-33)/126))+.26*sin(5*t)
        at.z += -SOLE+.053*air*sin(phase-.73)
        body.key(f,at=at)
        q.make_compatible(body.obj.rotation_quaternion)
        body.obj.rotation_quaternion = q
        body.obj.keyframe_insert(data_path='rotation_quaternion',frame=f)
        flutter(wings,f,phase,.238+.236*beat+.445*air,.88-.334*air-.017*beat)
        tuck(pairs,f,ease((n-45)/11)*ease((144-n)/11))
        drink(tube,f,0)
    return body


def portrait():
    scene = reset(8)
    body = dance()
    finish(0)
    studio(scene,1.56,6,.02,elevation=.16,macro=True)
    light('Reflected sun',(1.4,-2,-1.7),'FFF3CC',145,2.4,(0,0,1.1))
    scene.world.color = (.79,.83,1)
    camera = scene.camera
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = 6.05
    camera.location = (-1.24,-10,2.28)
    camera.rotation_euler = (Vector((0,10,-.44))).to_track_quat('-Z','Y').to_euler()
    scene.render.resolution_x = scene.render.resolution_y = 1080
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = .176
    scene.cycles.samples = 64
    for f,title in ((1,'Poised'),(44,'Take off'),(74,'Climb'),
                    (96,'Wheel'),(125,'Return'),(148,'Touch down')):
        scene.timeline_markers.new(title,frame=f)
    return scene,body.obj


def follow(scene,body):
    """Move the camera for the transparent plates and retain the world path."""
    eye = scene.camera
    eye.data.ortho_scale = FIELD
    centre = TARGET+eye.rotation_euler.to_matrix()@Vector((0,0,10))
    axis = eye.rotation_euler.to_matrix().inverted()
    path = []
    for frame,t in frames(1):
        scene.frame_set(frame)
        at = body.matrix_world.translation-Vector((0,0,-SOLE))
        eye.location = centre+at
        eye.keyframe_insert(data_path='location',frame=frame)
        x,y,_ = axis@at/FIELD
        path.append([round(x,6),round(-y,6)])
    return path


def publish(folder,tile):
    scene,body = portrait()
    folder.mkdir(exist_ok=True,parents=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene.render.filepath = '//renders/garden-'
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/'papilio.blend'),compress=True)
    path = follow(scene,body)
    out = folder/'papilio'
    out.mkdir(exist_ok=True)
    (out/'path.json').write_text(json.dumps(path))
    scene.render.resolution_x = scene.render.resolution_y = tile
    scene.render.use_persistent_data = True
    scene.cycles.use_denoising = False
    for frame in range(1,len(path)):
        scene.frame_set(frame)
        scene.render.filepath = str(out/f'{frame:03}.png')
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--studio', type=Path, default=HERE/'renders')
    parser.add_argument('--tile', type=int, default=136)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    publish(args.studio.resolve(),args.tile)
