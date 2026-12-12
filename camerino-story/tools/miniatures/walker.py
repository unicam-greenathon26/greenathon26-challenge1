"""Export the festival guide with four independent Blender animation tracks."""
import argparse
from math import cos, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from actors import RED, Player
from glider import balance, deck, float_on_air, rest, wings
from model import Part, finish, frames, paint, parts, reset
from performance import stride
from studio import studio, stash, export_tracks


def breathe(actor, planted=False):
    for f,t in frames(3):
        rise = .002*cos(2*t)
        if planted:
            actor.root.obj.location.z = 1.056
            actor.top.key(f,at=(0,0,rise))
        else:
            actor.root.key(f, at=(0,0,1.053+rise))
        actor.top.key(f, rot=(.018*sin(2*t),.048*cos(t),.042*sin(2*t)))
        actor.head.key(f, rot=(-.154+.055*cos(2*t),.094*sin(t),.33*sin(t)))
        for side, (upper, lower) in zip((-1,1),actor.arms):
            upper.key(f, rot=(.048*sin(2*t),-side*(.29+.043*sin(2*t)),.036*side))
            lower.key(f, rot=(-.346+.07*cos(2*t),-.063*side,0))
        for leg in actor.legs:
            for joint in leg:
                joint.key(f, rot=(0,0,0))


def wardrobe():
    """Give the cap, sleeves and doublet one fabric material the visitor can tint."""
    fabric = bpy.data.materials.new('Livery')
    fabric.use_nodes = True
    shader = fabric.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value = .79
    shader.inputs['Base Color'].default_value = (*paint(RED),1)
    for part in parts:
        if paint(RED) not in part.colors:
            continue
        mesh = part.obj.data
        mesh.materials.append(fabric)
        # Some exporters share a colour buffer between material primitives.
        for color, entry in zip(part.colors, mesh.color_attributes['Glaze'].data):
            if color == paint(RED):
                entry.color = (1,1,1,1)
        for face in mesh.polygons:
            if part.colors[face.vertices[0]] == paint(RED):
                face.material_index = 1
    return shader.inputs['Base Color']


def build(output, folder, preview):
    scene = reset(4)
    ride = Part('Ride')
    guide = Player(ride,(0,0,0),.58)
    glider = deck(ride)
    breathe(guide)
    rest(ride,glider)
    stash('idle')
    stride(guide,running=False,cycles=4,fit_soles=True)
    rest(ride,glider)
    stash('walk')
    stride(guide,running=True,cycles=7,fit_soles=True)
    rest(ride,glider)
    stash('run')
    wings(glider)
    balance(guide)
    float_on_air(ride,glider)
    stash('glide')
    finish(0)
    fabric = wardrobe()
    scene.frame_set(1)
    # Each take holds the map at one size. Its size differs across takes.
    export_tracks(output/'guide.glb',keep_static=True)
    scene.frame_set(9)
    studio(scene, focus=.956, width=2.32, azimuth=.3)
    camera = scene.camera
    camera.location.z = 1.86
    camera.rotation_euler = (Vector((.056,0,.956))-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.sensor_fit = 'VERTICAL'
    camera.data.sensor_height = 36
    scene.render.resolution_x = 270
    scene.render.resolution_y = 400
    folder.mkdir(exist_ok=True,parents=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/'guide.blend'),compress=True)
    if preview:
        for i,cloth in enumerate(('D2382E','3F8FD0','2F9A62','C9A04A'),1):
            fabric.default_value = (*paint(cloth),1)
            scene.render.filepath = str(folder/f'guide-{i}.png')
            bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--glb', type=Path, default=HERE.parents[1]/'frontend/public/game/assets/stage')
    parser.add_argument('--studio', type=Path, default=HERE/'renders')
    parser.add_argument('--preview', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    build(args.glb.resolve(), args.studio.resolve(), args.preview)
