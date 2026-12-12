"""An eight-second pop-up invitation to Kids mode. Render with Blender 5.3."""
import argparse
import os
from pathlib import Path
import sys
import time

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from binding import binding
from cinema import device
from model import reset, finish
from paper_fold import ease
from paper_light import glow, lamps, surfaces
from paper_pip import performer, pulse
from paper_print import groves, sky
from paper_stage import table, lantern, rooftops
from paper_town import town
from paper_star import guide_star, motes, wake

SCALE = .23
LENGTH = 192


def lens(scene):
    data = bpy.data.cameras.new('Book lens')
    eye = bpy.data.objects.new('Book lens',data)
    scene.collection.objects.link(eye)
    scene.camera = eye
    data.dof.use_dof = True
    data.dof.aperture_blades = 9
    data.dof.aperture_fstop = 3.2
    data.clip_start = .036
    data.clip_end = 12
    data.lens = 48
    for f in range(0,LENGTH+2):
        drift = ease(f/169)
        approach = pulse(f,12,74,89,181)
        target = Vector((-.353+.201*approach,.206,.699-.038*approach-.073*drift))
        view = Vector((-.391+1.271*approach+1.111*drift,
                       -7.383+.184*approach-.032*drift,4.173-.726*drift-.664*approach))
        axis = (target-view).normalized()
        eye.location = view*SCALE
        eye.rotation_euler = axis.to_track_quat('-Z','Y').to_euler()
        eye.keyframe_insert(data_path='location',frame=f)
        eye.keyframe_insert(data_path='rotation_euler',frame=f)
        # Rack from the owl to the hinge and return to the wave at the end.
        pip = Vector((.537,1.661,1.279))
        cover = Vector((-.391,-.227,.67))
        focus = pip.lerp(cover,.378+.622*pulse(f,1,39,89,136))
        data.dof.focus_distance = (focus-view).dot(axis)*SCALE
        data.dof.keyframe_insert(data_path='focus_distance',frame=f)


def build():
    scene = reset(8)
    desk = table(SCALE)
    lantern(desk)
    rooftops(desk)
    pages = binding(desk)
    sky(pages[1])
    groves(pages[0])
    town(pages)
    performer(desk)
    guide_star(desk,SCALE)
    wake(desk)
    motes(desk)
    finish(0)
    surfaces(scene)
    lamps(scene,SCALE)
    lens(scene)
    glow(scene)
    scene.frame_end = LENGTH
    for f,name in [(1,'The cover'),(18,'Pip points'),(31,'Lift'),
                   (63,'Moonlight'),(84,'Bells'),(115,'The trail'),
                   (134,'A wave'),(181,'The open town')]:
        scene.timeline_markers.new(name,frame=f)
    scene.frame_set(1)
    return scene


def render(args):
    scene = build()
    device(scene,args.metal)
    scene.render.engine = 'CYCLES'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = .693
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = .36
    scene.render.resolution_x = args.width
    scene.render.resolution_y = args.width*3//5
    scene.render.resolution_percentage = 100
    scene.render.use_persistent_data = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.compression = 12
    scene.cycles.samples = args.samples
    scene.cycles.adaptive_threshold = .021
    scene.cycles.max_bounces = 5
    scene.cycles.use_denoising = True
    frames = args.frames or range(1,LENGTH+1)
    if any(f < 1 or f > LENGTH for f in frames):
        raise ValueError(f'Expected frames between 1 and {LENGTH}')
    dest = args.out.resolve()
    dest.mkdir(exist_ok=True,parents=True)
    if args.save or args.projects_only:
        scene.render.filepath = '//renders/storybook-'
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(dest/'storybook.blend'),compress=True)
    if args.projects_only:
        return
    for f in frames:
        target = dest/f'{f:04d}.png'
        if target.exists() and not args.replace:
            continue
        scene.frame_set(f)
        scene.render.filepath = str(dest/f'tmp-{f:04d}.png')
        start = time.monotonic()
        bpy.ops.render.render(write_still=True)
        os.replace(scene.render.filepath,target)
        print(f'storybook {f}/{LENGTH} {time.monotonic()-start:.2f}s',flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,default=HERE/'renders'/'book')
    parser.add_argument('--frames',type=int,nargs='+')
    parser.add_argument('--metal',action='store_true')
    parser.add_argument('--width',type=int,default=1920)
    parser.add_argument('--samples',type=int,default=64)
    parser.add_argument('--replace',action='store_true')
    parser.add_argument('--save',action='store_true')
    parser.add_argument('--projects-only',action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    render(args)
