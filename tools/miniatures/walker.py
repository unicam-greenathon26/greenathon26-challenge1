"""Export the festival guide with three independent Blender animation tracks."""
import argparse
from math import cos, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from actors import RED, Player
from model import finish, frames, paint, parts, reset
from performance import stride
from studio import studio


def breathe(actor):
    for f,t in frames(3):
        actor.root.key(f, at=(0,0,1.053+.002*cos(2*t)))
        actor.top.key(f, rot=(.018*sin(2*t),.048*cos(t),.042*sin(2*t)))
        actor.head.key(f, rot=(-.154+.055*cos(2*t),.094*sin(t),.33*sin(t)))
        for side, (upper, lower) in zip((-1,1),actor.arms):
            upper.key(f, rot=(.048*sin(2*t),-side*(.29+.043*sin(2*t)),.036*side))
            lower.key(f, rot=(-.346+.07*cos(2*t),-.063*side,0))
        for leg in actor.legs:
            for joint in leg:
                joint.key(f, rot=(0,0,0))


def stash(label):
    """Combine the actions for each joint by naming their NLA tracks alike."""
    for part in parts:
        data = part.obj.animation_data
        if not data:
            continue
        if data.action:
            action, slot = data.action, data.action_slot
            data.action = None
        else:
            # Eyes and feather keep their original cycles in all three gaits.
            first = data.nla_tracks[0].strips[0]
            action, slot = first.action, first.action_slot
        track = data.nla_tracks.new()
        track.name = label
        strip = track.strips.new(label, 1, action)
        strip.action_slot = slot
        strip.extrapolation = 'NOTHING'
        track.mute = label != 'idle'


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
    guide = Player(None,(0,0,0),.58)
    breathe(guide)
    stash('idle')
    stride(guide,running=False,cycles=4)
    stash('walk')
    stride(guide,running=True,cycles=7)
    stash('run')
    finish(0)
    fabric = wardrobe()
    scene.frame_set(1)
    # The NLA exporter samples intermediate poses and can leave local offsets
    # on unkeyed axes. Keep the original joint pivots for the editable file.
    pivots = {p.obj: p.obj.matrix_basis.copy() for p in parts}
    output.mkdir(exist_ok=True,parents=True)
    bpy.ops.export_scene.gltf(
        filepath=str(output/'guide.glb'), export_format='GLB', export_animation_mode='NLA_TRACKS',
        export_animations=True, export_anim_slide_to_zero=True, export_frame_range=True,
        export_force_sampling=True,
        export_texcoords=False, export_vertex_color='MATERIAL')
    for obj, transform in pivots.items():
        obj.matrix_basis = transform
    for part in parts:
        data = part.obj.animation_data
        if data:
            for track in data.nla_tracks:
                track.mute = track.name != 'idle'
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
