"""Export an animated set for the browser and light a copy for Cycles."""
from contextlib import contextmanager
import json
import struct
from pathlib import Path

import bpy
from mathutils import Vector

from model import curves, finish, paint, parts, restore_mobile_paint


def light(name, pos, color, watts, size, target):
    lamp = bpy.data.lights.new(name, 'AREA')
    lamp.shape = 'DISK'
    lamp.size = size
    lamp.energy = watts
    lamp.color = paint(color)
    obj = bpy.data.objects.new(name, lamp)
    bpy.context.collection.objects.link(obj)
    obj.location = pos
    obj.rotation_euler = (Vector(target)-Vector(pos)).to_track_quat('-Z', 'Y').to_euler()


def studio(scene, focus=1.65, width=9.6, azimuth=.15, night=False, elevation=.68, macro=False):
    data = bpy.data.cameras.new('Portrait lens')
    camera = bpy.data.objects.new('Portrait lens', data)
    scene.collection.objects.link(camera)
    target = (0, 0, focus)
    camera.location = (azimuth*width, -1.95*width, focus+elevation*width)
    camera.rotation_euler = (Vector(target)-camera.location).to_track_quat('-Z', 'Y').to_euler()
    data.lens = 74
    data.clip_end = 200
    scene.camera = camera
    scene.render.engine = 'CYCLES'
    scene.render.film_transparent = True
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.cycles.samples = 16
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.world = bpy.data.worlds.new('Skylight')
    scene.world.color = (.09,.12,.28) if night else (.68,.75,.91)
    k = (width/9.6)**2
    # Match the angular size of the softboxes for life-sized small subjects.
    box = width/9.6 if macro else 1
    pos = lambda x,y,z: (width*x/9.6, width*y/9.6, focus+width*z/9.6)
    light('Sun', pos(-5,-6,8), 'A7BBFF' if night else 'FFE2B8', k*(370 if night else 1350), 4.5*box, target)
    light('Fill', pos(5,-3,4), '97C1FF', k*(220 if night else 470), 5*box, target)
    light('Edge', pos(2,4,5), 'C9CDFF' if night else 'FFDA94', k*(760 if night else 1080), 3*box, target)
    if (fire := bpy.data.materials.get('Light')):
        # Let the painted flame emit light without reflecting the fill lamps.
        nodes = fire.node_tree.nodes
        output = next(n for n in nodes if n.type == 'OUTPUT_MATERIAL')
        colors = next(n for n in nodes if n.type == 'VERTEX_COLOR')
        shader = nodes.new('ShaderNodeEmission')
        shader.inputs['Strength'].default_value = 3.1
        fire.node_tree.links.new(colors.outputs['Color'],shader.inputs['Color'])
        fire.node_tree.links.new(shader.outputs[0],output.inputs['Surface'])
    if night:
        light('Firelight', (0,-2.1,1.3), 'FF730D', 155, 1.8, (0,1,1.2))


@contextmanager
def sampling(scene, rate):
    """Expose fractional film poses to the integer-frame glTF sampler.

    Stretch the action and raise its rate by the same amount, preserving
    seconds. Restore the editable 24 fps scene before saving or filming.
    """
    if rate == 1:
        yield
        return

    def retime(factor):
        for obj in scene.objects:
            for curve in curves(obj):
                for key in curve.keyframe_points:
                    key.co_ui.x = 1 + (key.co.x-1)*factor
                curve.update()
        scene.render.fps = round(scene.render.fps*factor)
        scene.frame_end = round(1+(scene.frame_end-1)*factor)
        scene.frame_set(1)

    retime(rate)
    try:
        yield
    finally:
        retime(1/rate)


def export(scene, name, output, ao=10, rate=1):
    """Export all joints on the same timeline including the closing loop pose."""
    finish(ao)
    tabletop = name in ('camerino','vigilia','corteo','corsa','spada','archivio',
                        'medal','palazzo','duomo','santamaria','rocca')
    if tabletop:
        from finishes import mark_finishes
        mark_finishes(parts)
    if name == 'archivio':
        from folio import illuminate
        illuminate(parts)
    output = Path(output)
    output.mkdir(exist_ok=True, parents=True)
    file = output / (name+'.glb')
    with sampling(scene,rate):
        bpy.ops.export_scene.gltf(
            filepath=str(file), export_format='GLB', export_animation_mode='ACTIVE_ACTIONS',
            export_nla_strips_merged_animation_name=name, export_vertex_color='ACTIVE',
            export_frame_range=True, export_animations=True, export_texcoords=name=='archivio',
            export_attributes=tabletop,
            export_force_sampling=True, export_bake_animation=True)
    restore_mobile_paint()
    with file.open('rb') as f:
        f.seek(12)
        length, kind = struct.unpack('<I4s', f.read(8))
        data = json.loads(f.read(length))
    clips = data['animations']
    assert kind == b'JSON' and len(clips) == 1 and clips[0]['channels']
    print(name, len(data['meshes']), 'meshes', len(clips[0]['channels']), 'channels',
          file.stat().st_size//1024, 'KiB')


def save(scene, name, folder, preview=False, **lens):
    studio(scene, **lens)
    folder = Path(folder)
    folder.mkdir(exist_ok=True, parents=True)
    scene.render.filepath = str(folder / (name+'.png'))
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / (name+'.blend')), compress=True)
    if preview:
        render_poster(scene,name)


def render_poster(scene, name):
    # The same materials as the editable sets, including the four landmarks.
    from workshop import tabletop
    tabletop(scene,name)
    scene.frame_set(1)
    bpy.ops.render.render(write_still=True)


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
            # Eyes and feather keep their original cycles in each gait.
            first = data.nla_tracks[0].strips[0]
            action, slot = first.action, first.action_slot
        track = data.nla_tracks.new()
        track.name = label
        strip = track.strips.new(label, 1, action)
        strip.action_slot = slot
        strip.extrapolation = 'NOTHING'
        track.mute = label != 'idle'


def export_tracks(file, keep_static=False):
    """Export synchronized NLA actions and restore the local pivots."""
    # The NLA exporter samples intermediate poses and can leave local offsets
    # on unkeyed axes. Keep the original joint pivots for the editable file.
    pivots = {p.obj: p.obj.matrix_basis.copy() for p in parts}
    file.parent.mkdir(exist_ok=True,parents=True)
    bpy.ops.export_scene.gltf(
        filepath=str(file), export_format='GLB', export_animation_mode='NLA_TRACKS',
        export_animations=True, export_anim_slide_to_zero=True, export_frame_range=True,
        export_force_sampling=True,
        export_optimize_animation_keep_anim_object=keep_static,
        export_texcoords=False, export_vertex_color='MATERIAL')
    for obj, transform in pivots.items():
        obj.matrix_basis = transform
    for part in parts:
        data = part.obj.animation_data
        if data:
            for track in data.nla_tracks:
                track.mute = track.name != 'idle'
