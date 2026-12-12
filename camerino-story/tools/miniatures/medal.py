"""Blender animation for the last I spy reveal. One turn, a wink and a bow."""
import argparse
from math import cos, sin, tau, exp
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))

from actors import owl_model
from model import reset
from rosette import prize, silk
from studio import export, studio


def pose(coin):
    pip, head, eyes, wings = owl_model(coin, (0,-.469,-.599), .894)
    for f in range(1,74):
        time = (f-1)/24
        travel = min(1,time/1.125)
        rotation = travel*travel*(3-2*travel)
        settle = max(0,time-1.125)
        spring = sin(11*settle)*exp(-3.4*settle)
        coin.key(f, at=(0,0,.276*sin(travel*3.14159)+.091*spring),
                 rot=(-.097+.22*sin(tau*travel)+.078*spring, -.075*cos(tau*travel)+.042*spring,
                      tau*(rotation-1)-.37*(1-travel)+.271*spring))
        # Pip leans out of the relief, raises both wings, then dips his head.
        wave = exp(-8*(time-1.56)**2)
        bow = exp(-19*(time-2.28)**2)
        pip.key(f, at=(0,-.469-.093*wave,-.599+.05*wave),rot=(.045*bow,.036*spring,.09*spring))
        head.key(f, rot=(.11-.32*wave+.34*bow,-.16*wave,.075-.13*bow))
        blink = max(exp(-154*(time-1.24)**2), exp(-102*(time-2.29)**2))
        eyes.key(f, scale=(1,1,1-.963*blink))
        for sign, wing in zip((-1,1),wings):
            wing.key(f,rot=(.19,-sign*(.08+(.885+.545*cos(time*26))*wave),0))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--glb', type=Path, default=HERE.parents[1]/'frontend/public/game/assets/stage')
    parser.add_argument('--studio', type=Path, default=HERE/'renders')
    parser.add_argument('--preview', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    scene = reset(3)
    coin = prize()
    silk(coin)
    pose(coin)
    export(scene,'medal',args.glb.resolve(),14)
    studio(scene, focus=-.29, width=4.8)
    camera = scene.camera
    camera.location = (.44,-9.54,.679)
    camera.rotation_euler = (Vector((0,0,-.29))-camera.location).to_track_quat('-Z','Y').to_euler()
    scene.render.resolution_y = 1280
    for name, f in [('Turn',1),('Six stars',28),('Bow',56)]:
        scene.timeline_markers.new(name,frame=f)
    folder = args.studio.resolve()
    folder.mkdir(exist_ok=True,parents=True)
    scene.frame_set(1)
    scene.render.filepath = str(folder/'medal.png')
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/'medal.blend'),compress=True)
    if args.preview:
        scene.frame_set(scene.frame_end)
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
