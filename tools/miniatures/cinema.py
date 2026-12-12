"""Render the editable Blender sets as a film strip, one PNG per frame."""
import argparse
from math import cos, sin, tau
import os
from pathlib import Path
from random import Random
import sys
import time

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from films import PALIO, SHOT_FRAMES
from model import paint
from shots import SHOTS, direct

# Ground, horizon and zenith colours
HORIZON = {
    'camerino': ('EECF85','75CDFA','2676C1'),
    'vigilia': ('8F4143','38376F','100D3A'),
    'corteo': ('EAB375','B9D2C5','77A3BF'),
    'corsa': ('ECAF74','69D7E6','3676A5'),
    'spada': ('E7824B','FFCC57','FC704C'),
    'archivio': ('734F78','DAA080','50305C'),
}


def backdrop(scene, name):
    """A continuous curved cyclorama so the full model casts a contact shadow."""
    ground,sky,high = map(paint,HORIZON[name])
    curve = [(-35,-.69,ground), (3,-.69,ground)]
    for i in range(1,17):
        angle = tau/4*i/16
        t = sin(angle)
        color = tuple(c*(1-t) + s*t*(1-t**6) + h*t**7 for c,s,h in zip(ground,sky,high))
        curve.append((3+5*sin(angle),4.31-5*cos(angle),color))
    curve.extend([(10,11,high),(12,38,high)])
    vertices = [(x,y,z) for y,z,_ in curve for x in (-65,65)]
    faces = [(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(curve)-1)]
    mesh = bpy.data.meshes.new('Cyclorama')
    mesh.from_pydata(vertices,[],faces)
    colors = mesh.color_attributes.new(name='Sky', type='FLOAT_COLOR', domain='POINT')
    for i,(_,_,color) in enumerate(curve):
        for j in (0,1):
            colors.data[i*2+j].color = (*color,1)
    for face in mesh.polygons:
        face.use_smooth = True
    mat = bpy.data.materials.new('Horizon')
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value = .95
    shader.inputs['Emission Strength'].default_value = .23 if name == 'vigilia' else .5
    attr = mat.node_tree.nodes.new('ShaderNodeVertexColor')
    attr.layer_name = 'Sky'
    for k in ('Base Color','Emission Color'):
        mat.node_tree.links.new(attr.outputs['Color'],shader.inputs[k])
    mesh.materials.append(mat)
    scene.collection.objects.link(bpy.data.objects.new('Stage surround',mesh))


def dust(scene, name):
    """Small distant glints catch the lens. They do not illuminate the set."""
    rng = Random(23)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1)
    bead = bpy.context.active_object
    bead.name = 'Mote'
    mat = bpy.data.materials.new('Dust')
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    lamp = nodes.new('ShaderNodeEmission')
    lamp.inputs['Color'].default_value = (*paint('FFE9A7'),1)
    lamp.inputs['Strength'].default_value = 4
    mat.node_tree.links.new(lamp.outputs[0],nodes.get('Material Output').inputs[0])
    bead.data.materials.append(mat)
    for i in range(97 if name in ('vigilia','spada','archivio') else 42):
        obj = bead
        if i:
            obj = bead.copy()
            scene.collection.objects.link(obj)
        obj.visible_shadow = obj.visible_diffuse = obj.visible_glossy = False
        obj.visible_transmission = False
        x,y,z = rng.uniform(-8,8),rng.uniform(1.21,5),rng.uniform(.9,5.7)
        scale = rng.uniform(.016,.054)
        for f in range(1,146,8):
            phase = f*tau/144
            obj.location = (x+.34*sin(phase+i),y+.21*cos(phase+i*.1),z+.53*sin(phase*.5+i))
            obj.scale = (scale*(.64+.35*cos(phase*2+i)),)*3
            obj.keyframe_insert(data_path='location',frame=f)
            obj.keyframe_insert(data_path='scale',frame=f)


def closeups(scene):
    # Round only the soft silhouettes. Buildings, books and drums keep their
    # hard edges. The interactive GLBs stay at the original mesh resolution.
    soft = ('Smile','Blink','Brows','Grin','Ostrich plume','Owl gaze','Owl blink','Flight feather',
            'Pip','Sleeve','Flicker','Cuff','Boot')
    for obj in scene.objects:
        if obj.type == 'MESH' and obj.name.split('.')[0] in soft:
            smooth = obj.modifiers.new('Close-up finish','SUBSURF')
            smooth.levels = 0
            smooth.render_levels = 1


def lighting(scene, name):
    # A subtle grain in the moulded paint catches grazing light in close-ups.
    paint_layer = bpy.data.materials['Paint'].node_tree
    bump = paint_layer.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .24
    bump.inputs['Distance'].default_value = .00135
    grain = paint_layer.nodes.new('ShaderNodeTexNoise')
    grain.inputs['Scale'].default_value = 153
    grain.inputs['Detail'].default_value = 2
    shader = paint_layer.nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value = .54
    paint_layer.links.new(grain.outputs['Fac'],bump.inputs['Height'])
    paint_layer.links.new(bump.outputs['Normal'],shader.inputs['Normal'])
    if name in ('vigilia','archivio'):
        from firelight import light_wicks
        from paper_light import glow
        light_wicks(scene)
        glow(scene,strength=.332,threshold=1.043,size=.234)
    if name == 'vigilia':
        from firelight import light_hearth
        light_hearth(scene)
        scene.world.color = (.059,.071,.248)
        bpy.data.lights['Edge'].energy = 1130
        lamp = bpy.data.lights['Firelight']
        for f in range(0,147,2):
            lamp.energy = 108+16*sin(f*.34)+10*cos(f*.85)+9*sin(f*.568)
            lamp.keyframe_insert(data_path='energy',frame=f)
    if name == 'archivio':
        scene.world.color = (.23,.16,.29)
        bpy.data.lights['Fill'].energy = 255
        bpy.data.lights['Sun'].color = paint('FFCC8F')
        bpy.data.lights['Edge'].energy = 1340


def device(scene, metal):
    if not metal:
        return
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL'
    for dev in prefs.get_devices_for_type('METAL'):
        dev.use = dev.type == 'METAL'
    scene.cycles.device = 'GPU'


def render(name,args):
    folder = args.studio.resolve()
    bpy.ops.wm.open_mainfile(filepath=str(folder/(name+'.blend')))
    scene = bpy.context.scene
    direct(scene,name)
    # The tabletop and the close-up film share the same nine finishes.
    # Older sets have a single paint slot but still need smooth silhouettes.
    from workshop import dress
    if not dress(scene):
        closeups(scene)
    backdrop(scene,name)
    dust(scene,name)
    lighting(scene,name)
    render_frames(scene,name,args,PALIO.shots)


def render_frames(scene,name,args,order):
    """Render consecutive six-second reels and resume from complete PNGs."""
    device(scene,args.metal)
    scene.render.film_transparent = False
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = .36
    scene.render.resolution_x = args.width
    scene.render.resolution_y = args.width*9//16
    scene.render.use_persistent_data = True
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.compression = 12
    scene.cycles.samples = args.samples
    # The close-ups resolve individual threads and bright moving highlights.
    scene.cycles.adaptive_threshold = .016 if name in PALIO.shots else .028
    scene.cycles.max_bounces = 4
    scene.cycles.use_denoising = True
    scene.frame_start,scene.frame_end = 1,SHOT_FRAMES
    scene.frame_set(1)
    frames = args.frames or range(1,SHOT_FRAMES+1)
    if any(f < 1 or f > SHOT_FRAMES for f in frames):
        raise ValueError('Expected shot frames between 1 and 144')
    dest = args.out.resolve()
    dest.mkdir(exist_ok=True,parents=True)
    if args.save or args.projects_only:
        scene.render.filepath = '//renders/'+name+'-'
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(dest/(name+'.blend')),relative_remap=False,compress=True)
    if args.projects_only:
        return
    for frame in frames:
        number = order.index(name)*SHOT_FRAMES+frame
        target = dest/f'{number:04d}.png'
        if target.exists() and not args.replace:
            continue
        scene.frame_set(frame)
        scene.render.filepath = str(dest/f'tmp-{number:04d}.png')
        start = time.monotonic()
        bpy.ops.render.render(write_still=True)
        os.replace(scene.render.filepath,target)
        print(f'{name} {number}/{SHOT_FRAMES*len(order)} {time.monotonic()-start:.2f}s',flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('scenes',nargs='*')
    parser.add_argument('--studio',type=Path,default=HERE/'renders')
    parser.add_argument('--out',type=Path,default=HERE/'renders'/PALIO.footage)
    parser.add_argument('--frames',type=int,nargs='+')
    parser.add_argument('--metal',action='store_true')
    parser.add_argument('--width',type=int,default=1920)
    parser.add_argument('--samples',type=int,default=80)
    parser.add_argument('--replace',action='store_true')
    parser.add_argument('--save',action='store_true')
    parser.add_argument('--projects-only',action='store_true',
                        help='Save the editable scenes without rendering the frames')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    for chapter in args.scenes or SHOTS:
        if chapter not in SHOTS:
            parser.error('Unknown scene '+chapter)
        render(chapter,args)
