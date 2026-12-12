"""Light the animated swift from behind and render one seamless turn for the skyline."""
from argparse import ArgumentParser
from pathlib import Path
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))

from studio import light


def sky(folder):
    bpy.ops.wm.open_mainfile(filepath=str(folder/'swift.blend'),load_ui=False,use_scripts=False)
    scene = bpy.context.scene
    for ob in scene.objects:
        if ob.type == 'LIGHT':
            ob.hide_render = True
    scene.world.color = (.29,.34,.41)
    light('Evening sun',(-.35,.52,1.4),'FFDDAC',44,.84,(0,0,.03))
    scene.render.resolution_x = scene.render.resolution_y = 96
    scene.render.use_persistent_data = True
    scene.cycles.samples = 48
    scene.cycles.use_denoising = False
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = .16
    camera = scene.camera
    camera.data.lens = 62
    camera.location = (.44,-.662,-.39)
    camera.rotation_euler = (-camera.location).to_track_quat('-Z','Y').to_euler()
    # Frame 193 repeats frame 1. Leave it out to keep the slow bank moving.
    out = folder / 'sky'
    out.mkdir(exist_ok=True)
    for frame in range(1,193):
        scene.frame_set(frame)
        scene.render.filepath = str(out/f'{frame:03}.png')
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--studio', type=Path, default=HERE/'renders')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    sky(args.studio.resolve())
