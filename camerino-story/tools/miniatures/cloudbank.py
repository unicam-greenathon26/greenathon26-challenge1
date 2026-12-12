"""Carry the two panoramic Cycles renders from cumulus.py into the flight."""
from math import cos, radians, sin, tau
from pathlib import Path

import bpy

from films import SHOT_FRAMES
from model import paint


CLOUDS = Path(__file__).resolve().parents[2]/'frontend/public/game/assets/stage'


def material(low, sunset):
    """Use the cloud radiance only on camera rays. The physical sky lights the set."""
    file = CLOUDS/('clouds-evening.webp' if low else 'clouds-day.webp')
    image = bpy.data.images.load(str(file))
    image.pack()
    image.filepath_raw = '//'+file.name
    mat = bpy.data.materials.new('Breeze')
    tree = mat.node_tree
    tree.nodes.clear()
    link = tree.links.new

    def node(name,x,y):
        shader = tree.nodes.new('ShaderNode'+name)
        shader.location = x,y
        return shader

    texture = node('TexImage',-810,0)
    texture.image = image
    texture.extension = 'EXTEND'
    colour = texture.outputs['Color']
    if sunset:
        tint = node('MixRGB',-476,214)
        tint.blend_type = 'MULTIPLY'
        tint.inputs[0].default_value = 1
        tint.inputs[2].default_value = (*paint('FFCB9C'),1)
        link(colour,tint.inputs[1])
        colour = tint.outputs[0]
    pigment = node('Emission',-218,139)
    pigment.inputs['Strength'].default_value = 2.64 if sunset else 1.34
    link(colour,pigment.inputs['Color'])
    weight = node('Math',-221,-152)
    weight.operation = 'MULTIPLY'
    weight.inputs[1].default_value = .58 if sunset else .8
    link(texture.outputs['Alpha'],weight.inputs[0])
    mix = node('MixShader',156,233)
    link(weight.outputs[0],mix.inputs[0])
    link(node('BsdfTransparent',-208,334).outputs[0],mix.inputs[1])
    link(pigment.outputs[0],mix.inputs[2])
    link(mix.outputs[0],node('OutputMaterial',353,211).inputs['Surface'])
    return mat


def cloudbank(scene, bearing, *, low=False, sunset=False, high=False):
    """Map the 50-degree band behind the mountains at half a kilometre.

    Mirror the day pass when the sun moves west. A finite radius keeps
    the parallax as the camera rises with Pip and banks around the clock.
    """
    n,m = 192,25
    vertices, uv, faces = [],[],[]
    for i in range(n+1):
        a = tau*(i/n-.5)
        for j in range(m+1):
            h = radians(50)*j/m
            vertices.append((sin(a)*cos(h),cos(a)*cos(h),sin(h)))
            uv.append((i/n if low else 1-i/n,j/m))
            if i and j:
                k = len(vertices)-1
                faces.append((k-m-2,k-1,k,k-m-1))
    mesh = bpy.data.meshes.new('Distant cloud field')
    mesh.from_pydata(vertices,[],faces)
    layer = mesh.uv_layers.new()
    for loop in mesh.loops:
        layer.data[loop.index].uv = uv[loop.vertex_index]
    mesh.materials.append(material(low,sunset))
    mesh.update()
    wind = bpy.data.objects.new('Valley wind',mesh)
    scene.collection.objects.link(wind)
    wind.scale = (532,532,757 if high else 479)
    wind.location.z = 56 if high else 16
    wind.visible_shadow = wind.visible_diffuse = wind.visible_glossy = False
    wind.visible_volume_scatter = wind.visible_transmission = False
    for frame,az in [(1,bearing),(SHOT_FRAMES+1,bearing-.011)]:
        wind.rotation_euler.z = az
        wind.keyframe_insert(data_path='rotation_euler',frame=frame)
