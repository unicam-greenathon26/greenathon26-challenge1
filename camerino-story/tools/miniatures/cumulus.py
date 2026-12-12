"""Render overlapping cloud volumes under the two lights of the festival walk.

Blender looks along positive Y in the middle of the panorama. Latitude
zero maps to the bottom edge. The browser shades the sky behind this
transparent pass and carries the cloud layer around the horizon.
"""
from argparse import ArgumentParser
from pathlib import Path
from math import atan2, cos, degrees, pi, radians, sin, tau
from random import Random
import sys
import bpy
import bmesh

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from model import paint, reset
from cinema import device
from aerial import daylight


def mist():
    """Fade out at the edge of each puff and break up the surface with 3D noise."""
    material = bpy.data.materials.new('Condensation')
    tree = material.node_tree
    tree.nodes.clear()
    link = tree.links.new
    def create(kind,x,y):
        node = tree.nodes.new('ShaderNode'+kind)
        node.location = (x,y)
        return node

    uv = create('TexCoord', -1150,30)
    curve = create('VectorMath',-914,-265)
    curve.operation = 'DISTANCE'
    curve.inputs[1].default_value = (.5,.5,.5)
    link(uv.outputs['Generated'],curve.inputs[0])
    noise = create('TexNoise',-895,168)
    noise.inputs['Scale'].default_value = 4.2
    noise.inputs['Detail'].default_value = 5
    noise.inputs['Roughness'].default_value = .58
    link(uv.outputs['Generated'],noise.inputs[0])
    def math(op, x, y, a, b):
        node = create('Math',x,y)
        node.operation = op
        link(a,node.inputs[0])
        if isinstance(b,float):
            node.inputs[1].default_value = b
        else:
            link(b,node.inputs[1])
        return node.outputs[0]
    distance = math('MULTIPLY',-670,-235,curve.outputs['Value'],2.26)
    high = math('MULTIPLY',-666,134,noise.outputs['Fac'],1.35)
    bias = math('ADD',-452,165,high,.128)
    mask = math('SUBTRACT',-260,57,bias,distance)
    mask.node.use_clamp = True
    dense = math('MULTIPLY',-58,58,mask,1.17)
    scatter = create('VolumeScatter',164,70)
    scatter.inputs['Color'].default_value = (.992,.992,.998,1)
    scatter.inputs['Anisotropy'].default_value = .336
    link(dense,scatter.inputs['Density'])
    link(scatter.outputs['Volume'],create('OutputMaterial',440,47).inputs['Volume'])
    return material


def field(scene):
    wind = bpy.data.objects.new('Breeze',None)
    scene.collection.objects.link(wind)
    for frame, angle in [(1,0),(97,-.032),(193,0)]:
        wind.rotation_euler.z = angle
        wind.keyframe_insert(data_path='rotation_euler',frame=frame)
    rng = Random(77449)
    mesh = bpy.data.meshes.new('Droplets')
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm,subdivisions=3,radius=1)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mist())
    # Each entry gives the bearing (in turns from the left edge),
    # elevation tangent, radius as a fraction of distance and vertical scale.
    banks = [
        (.018,.337,.064,.83), (.067,.445,.038,.49),
        (.107,.315,.093,.82), (.145,.262,.034,.66),
        (.209,.256,.068,.95), (.236,.21,.023,.47),
        (.303,.388,.092,1.22), (.342,.321,.042,.75),
        (.382,.211,.075,.85), (.435,.366,.054,.78),
        (.489,.208,.078,.79), (.536,.411,.101,1.36),
        (.629,.216,.062,.76), (.662,.243,.023,.69), (.684,.293,.059,.77),
        (.756,.393,.089,1.06), (.789,.326,.032,.63),
        (.869,.447,.072,.59), (.933,.271,.088,1.01),
        (.963,.226,.018,.88),
        (.039,.192,.052,.23), (.087,.538,.075,.22),
        (.253,.47,.091,.18), (.409,.504,.043,.31),
        (.565,.306,.064,.28), (.723,.254,.111,.21),
        (.815,.496,.065,.17), (.903,.334,.067,.21),
    ]
    for i,(bearing,altitude,size,rise) in enumerate(banks):
        angle = tau*(bearing-.5)
        depth = rng.uniform(94,147)
        width = size*depth
        level = depth*altitude
        pieces = [(0,0,(3.12,1.,.51)),(-.84,.17,(1.13,1.,.84)),(.86,.23,(1.13,1.,.966)),
                  (.12,.63,(1.2,1.11,1.12)),(-1.78,0,(.72,.59,.56)),(1.91,.083,(.72,.51,.51))]
        if rise < .4:
            pieces = pieces[:3]
        elif size>.075:
            pieces += [(rng.uniform(-1.35,1.35),rng.uniform(.76,1.1),(.72,.83,.88)),
                       (rng.choice([-1,1])*2.47, .07,(.82,.39,.33))]
        for j,(across,up,radii) in enumerate(pieces):
            puff = bpy.data.objects.new('Cumulus %d.%d'%(i,j),mesh)
            scene.collection.objects.link(puff)
            puff.parent = wind
            d = depth + width*rng.uniform(-.7,.7)
            x = across*width
            puff.location = (d*sin(angle)+x*cos(angle),d*cos(angle)-x*sin(angle),level+up*width*rise)
            puff.rotation_euler.z = -angle
            puff.scale = [r*width*rng.uniform(.79,1.24) for r in radii]
            puff.scale.z *= rise


def light(scene):
    """Align the afternoon and low sun with town.js, allowing for the Z-up scene."""
    azimuth = atan2(75, -44)
    daylight(scene, 48, degrees(azimuth), 6.6, 'FFF7ED', .154)
    tree = scene.world.node_tree
    sky = next(node for node in tree.nodes if node.type == 'TEX_SKY')
    fill = tree.nodes['Background'].inputs['Strength']
    sun = bpy.data.objects['Sunlight']
    for frame, height, power, colour, indirect, ev in [
        (1, 96, 6.6, 'FFF7ED', .154, 1.78),
        (193, 30, 5.75, 'FFA25F', .124, 2.15),
    ]:
        sky.sun_elevation = atan2(height, (75**2 + 44**2)**.5)
        sky.keyframe_insert(data_path='sun_elevation',frame=frame)
        fill.default_value = indirect
        fill.keyframe_insert(data_path='default_value',frame=frame)
        sun.location = (-75,-44,height)
        sun.rotation_euler = (-sun.location).to_track_quat('-Z','Y').to_euler()
        sun.keyframe_insert(data_path='location',frame=frame)
        sun.keyframe_insert(data_path='rotation_euler',frame=frame)
        sun.data.color = paint(colour)
        sun.data.energy = power
        sun.data.keyframe_insert(data_path='color',frame=frame)
        sun.data.keyframe_insert(data_path='energy',frame=frame)
        scene.view_settings.exposure = ev
        scene.view_settings.keyframe_insert(data_path='exposure',frame=frame)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=HERE/'renders')
    parser.add_argument('--width',type=int,default=4608)
    parser.add_argument('--samples',type=int,default=144)
    parser.add_argument('--metal',action='store_true')
    parser.add_argument('--projects-only',action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    dest = args.out.resolve()
    dest.mkdir(exist_ok=True,parents=True)
    s = reset(8)
    s.render.engine = 'CYCLES'
    s.cycles.volume_bounces = 4
    s.cycles.max_bounces = 6
    s.cycles.transparent_max_bounces = 40
    s.cycles.samples = args.samples
    s.cycles.use_denoising = True
    s.cycles.adaptive_threshold = .012
    s.render.resolution_x = args.width
    s.render.resolution_y = round(args.width*50/360)
    s.render.resolution_percentage = 100
    s.render.film_transparent = True
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGBA'
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium High Contrast'
    cam = bpy.data.cameras.new('Valley')
    cam.type = 'PANO'
    cam.panorama_type = 'EQUIRECTANGULAR'
    cam.latitude_min = 0
    cam.latitude_max = radians(50)
    cam.clip_end = 350
    s.camera = bpy.data.objects.new('Valley',cam)
    s.collection.objects.link(s.camera)
    s.camera.rotation_euler = (pi/2,0,0)
    field(s)
    light(s)
    passes = [(1,'day'),(193,'evening')]
    for frame, name in passes:
        s.timeline_markers.new(name,frame=frame)
    s.frame_set(1)
    s.render.filepath = '//renders/cumulus-'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest/'cumulus.blend'), relative_remap=False, compress=True)
    if args.projects_only:
        return
    device(s,args.metal)
    for frame, name in passes:
        s.frame_set(frame)
        s.render.filepath = str(dest/('clouds-'+name+'.png'))
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
