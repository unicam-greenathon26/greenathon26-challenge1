"""Two transparent layers for the sky and valleys on the landing page."""
from argparse import ArgumentParser
from math import pi, sin, tau
from pathlib import Path
from random import Random
import sys

import bmesh
import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cinema import device
from model import reset


def condensation(name, coverage):
    """Inside each volume, break up the ellipsoidal falloff with turbulent air."""
    m = bpy.data.materials.new(name)
    tree = m.node_tree
    tree.nodes.clear()
    link = tree.links.new

    def node(kind,x,y):
        o = tree.nodes.new('ShaderNode'+kind)
        o.location = (x,y)
        return o

    def combine(op, x, y, a, b):
        n = node('Math',x,y)
        n.operation = op
        link(a,n.inputs[0])
        if isinstance(b,float):
            n.inputs[1].default_value = b
        else:
            link(b,n.inputs[1])
        return n.outputs[0]

    pos = node('TexCoord', -1670, 0).outputs['Generated']
    distance = node('VectorMath',-1400,-246)
    distance.operation = 'DISTANCE'
    distance.inputs[1].default_value = (.5,.5,.5)
    link(pos,distance.inputs[0])
    stretch = node('VectorMath',-1400,99)
    stretch.operation = 'MULTIPLY'
    stretch.inputs[1].default_value = (4.6,1,1.51)
    link(pos,stretch.inputs[0])
    noise = node('TexNoise',-1150,80)
    link(stretch.outputs[0],noise.inputs['Vector'])
    for key,value in [('Scale',1.8),('Detail',6.5),('Roughness',.604),('Distortion',.35)]:
        noise.inputs[key].default_value = value
    edge = combine('MULTIPLY',-880,-216,distance.outputs['Value'],2.61)
    power = combine('MULTIPLY',-874,143,noise.outputs['Fac'],3.32)
    threshold = combine('SUBTRACT',-674,133,power,1.04)
    density = combine('SUBTRACT',-468,84,threshold,edge)
    density.node.use_clamp = True
    liquid = combine('MULTIPLY',-244,74,density,coverage)
    vapour = node('VolumeScatter',-23,65)
    vapour.inputs['Color'].default_value = (.95,.974,1,1)
    vapour.inputs['Anisotropy'].default_value = .275
    link(liquid,vapour.inputs['Density'])
    link(vapour.outputs[0],node('OutputMaterial',239,82).inputs['Volume'])
    return m


def layer(scene, high):
    rng = Random(2471 if high else 91)
    name = 'High wisps' if high else 'Valley fog'
    wind = bpy.data.objects.new(name, None)
    scene.collection.objects.link(wind)
    cloud = bpy.data.meshes.new(name)
    volume = bmesh.new()
    bmesh.ops.create_icosphere(volume,subdivisions=3,radius=1)
    volume.to_mesh(cloud)
    volume.free()
    cloud.materials.append(condensation(name,.29 if high else .68))
    mid = 6 if high else -6
    centres = [-35,-21,1,23,35] if high else [-33,-16,1,18,33]
    for i,x in enumerate(centres):
        height = rng.uniform(-1.61,1.61) if high else rng.uniform(-.87,.87)
        n = rng.randint(5,9) if high else rng.randint(8,13)
        for j in range(n):
            puff = bpy.data.objects.new(f'{name} {i+1}.{j+1}',cloud)
            scene.collection.objects.link(puff)
            puff.parent = wind
            half = min(rng.uniform(6.6,19.5),47.7-abs(x))
            centre = x + rng.uniform(-.86,.86)*(47.8-half-abs(x))
            centre = max(x-7,min(x+7,centre))
            depth = rng.uniform(-7.3,7.3)
            rise = rng.uniform(-1.11,1.11)
            thickness = rng.uniform(.53,1.94) if high else rng.uniform(1.13,3.52)
            puff.location = (centre,depth,mid+height+rise)
            puff.rotation_euler.y = rng.uniform(-.127,.059) if high else rng.uniform(-.093,.085)
            puff.scale = (half,rng.uniform(1.45,3.61),thickness)
    # A gentle in-place eddy for the editable scene. The browser samples
    # frame 1 and advects the two density fields at different speeds.
    for f in range(1,194,4):
        phase = tau*(f-1)/192
        wind.location = (.86*sin(phase),0,.211*sin(2*phase))
        wind.keyframe_insert(data_path='location',frame=f)


def build(width, samples):
    scene = reset(8)
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = samples
    scene.cycles.volume_bounces = 2
    scene.cycles.max_bounces = 4
    scene.cycles.transparent_max_bounces = 72
    scene.cycles.use_denoising = True
    scene.cycles.adaptive_threshold = .012
    scene.render.resolution_x = width
    scene.render.resolution_y = width//4
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.view_settings.view_transform = 'AgX'
    scene.world = bpy.data.worlds.new('Reflected skylight')
    scene.world.color = (.39,.46,.66)
    camera = bpy.data.cameras.new('Valley section')
    camera.type = 'ORTHO'
    camera.ortho_scale = 96
    scene.camera = bpy.data.objects.new('Valley section',camera)
    scene.collection.objects.link(scene.camera)
    scene.camera.location = (0,-73,0)
    scene.camera.rotation_euler = (pi/2,0,0)
    sun = bpy.data.lights.new('Beneath the clouds','SUN')
    sun.energy = 3.78
    sun.angle = .36
    sun.color = (1,.82,.59)
    key = bpy.data.objects.new('Beneath the clouds',sun)
    scene.collection.objects.link(key)
    key.location = (27,54,-7)
    key.rotation_euler = (-key.location).to_track_quat('-Z','Y').to_euler()
    layer(scene,True)
    layer(scene,False)
    scene.frame_set(1)
    return scene


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=HERE/'renders')
    parser.add_argument('--width',type=int,default=2048)
    parser.add_argument('--samples',type=int,default=160)
    parser.add_argument('--projects-only',action='store_true')
    parser.add_argument('--metal',action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    target = args.out.resolve()
    target.mkdir(exist_ok=True,parents=True)
    s = build(args.width,args.samples)
    s.render.filepath = '//renders/valley-'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(target/'valley.blend'),compress=True)
    if not args.projects_only:
        device(s,args.metal)
        s.render.filepath = str(target/'valley.png')
        bpy.ops.render.render(write_still=True)
