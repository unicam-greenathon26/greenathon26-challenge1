"""Light, surface fibres and colour for the pop-up book shot."""
from math import sin, cos

import bpy
from mathutils import Vector

from cinema import closeups, lighting
from model import paint, surface
from paper_stage import LAMP
from studio import light


def grain(name, rough, metallic, frequency, depth, stretch=None):
    """The pigment remains in the editable Glaze layer under the fibres."""
    tree = surface(name).node_tree
    b = tree.nodes['Principled BSDF']
    b.inputs['Metallic'].default_value = metallic
    b.inputs['Roughness'].default_value = rough
    bump = tree.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .256
    bump.inputs['Distance'].default_value = depth
    bump.location = (-231,27)
    texture = tree.nodes.new('ShaderNodeTexNoise')
    texture.location = (-551,-41)
    texture.inputs['Scale'].default_value = frequency
    texture.inputs['Detail'].default_value = 2.8
    if stretch:
        texture.inputs['Distortion'].default_value = 1.53
        coords = tree.nodes.new('ShaderNodeTexCoord')
        coords.location = (-1198,-34)
        axis = tree.nodes.new('ShaderNodeVectorMath')
        axis.operation = 'MULTIPLY'
        axis.location = (-917,-40)
        axis.inputs[1].default_value = stretch
        tree.links.new(coords.outputs['Object'],axis.inputs[0])
        tree.links.new(axis.outputs[0],texture.inputs['Vector'])
        mix = tree.nodes.new('ShaderNodeMixRGB')
        mix.blend_type = 'MULTIPLY'
        mix.inputs[0].default_value = .838
        mix.location = (-246,278)
        tree.links.new(b.inputs['Base Color'].links[0].from_socket,mix.inputs[1])
        tree.links.new(texture.outputs['Fac'],mix.inputs[2])
        tree.links.new(mix.outputs[0],b.inputs['Base Color'])
    tree.links.new(texture.outputs['Fac'],bump.inputs['Height'])
    tree.links.new(bump.outputs['Normal'],b.inputs['Normal'])


def emission(name, strength):
    mat = surface(name)
    tree = mat.node_tree
    b = tree.nodes['Principled BSDF']
    source = b.inputs['Base Color'].links[0].from_socket
    tree.links.new(source,b.inputs['Emission Color'])
    emit = b.inputs['Emission Strength']
    emit.default_value = strength
    return emit


def surfaces(scene):
    lighting(scene,'storybook')
    closeups(scene)
    grain('Bookcloth',.541,.02,339,.00068)
    grain('Gilding',.32,.733,210,.00032)
    grain('Silk',.45,.12,153,.00021)
    grain('Paper',.78,0,270,.00039)
    grain('Enamel',.33,.342,122,.00048)
    grain('Wax',.484,.0,116,.00048)
    grain('Walnut',.424,0,1.47,.00123,(1.6,31,9))
    emission('Glow',24)
    emission('Twilight',.931)
    emission('Haze',.713)
    emission('Distant',4.2)
    windows = emission('Lamplight',0)
    for f,level in [(1,0),(55,0),(74,3.9),(92,1.53),(110,2.1),(193,2.02)]:
        windows.default_value = level
        windows.keyframe_insert(data_path='default_value',frame=f)


def point(name, colour, power, size, pos):
    bulb = bpy.data.lights.new(name,'POINT')
    bulb.energy = power
    bulb.color = paint(colour)
    bulb.shadow_soft_size = size
    lamp = bpy.data.objects.new(name,bulb)
    bpy.context.collection.objects.link(lamp)
    lamp.location = pos
    return lamp


def lamps(scene, scale):
    scene.world = bpy.data.worlds.new('The blue hour')
    scene.world.color = (.042,.074,.144)
    target = Vector((0,.681,.629))*scale
    for name,pos,tone,watts,width in [
        ('Last sun',(.96,-3.949,4.753),'FFDEA9',6.98,2.95),
        ('Skylight',(-2.732,1.152,4.487),'A4D9FF',2.55,3.24),
        ('Edge',(1.32,3.571,3.244),'92DFFF',7.1,1.97),
        ('Fill',(3.289,-.852,2.525),'9ACAFF',1.415,2.15),
    ]:
        light(name,Vector(pos)*scale,tone,watts,width*scale,target)
    source = Vector((LAMP[0]+.061,LAMP[1]-.062,.625))*scale
    wick = point('Wick','FFA14A',.15,.025,source)
    for f in range(0,194,2):
        wick.data.energy = .457+.016*cos(.419*f)+.024*sin(.167*f)
        wick.data.keyframe_insert(data_path='energy',frame=f)
    bounce = point('Candlelight','FFB249',0,.139,Vector((-.465,.352,1.247))*scale)
    for f,w in [(1,0),(46,0),(66,.32),(84,.58),(104,.33),(193,.241)]:
        bounce.data.energy = w
        bounce.data.keyframe_insert(data_path='energy',frame=f)


def glow(scene, strength=.869, threshold=1.17, size=.164, name='Candle glow'):
    # Blender 5.3 compositor stack. Keep the optical halo local to hot areas.
    group = bpy.data.node_groups.new(name,'CompositorNodeTree')
    scene.compositor_effects.new(name).node_group = group
    group.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    image = group.nodes.new('CompositorNodeRLayers')
    image.location = (-428,78)
    scatter = group.nodes.new('CompositorNodeGlare')
    scatter.location = (-91,78)
    for socket,value in [('Type','Fog Glow'),('Quality','High'),('Threshold',threshold),
                       ('Smoothness',.52),('Size',size),('Strength',strength)]:
        scatter.inputs[socket].default_value = value
    out = group.nodes.new('NodeGroupOutput')
    out.location = (316,78)
    group.links.new(image.outputs['Image'],scatter.inputs['Image'])
    group.links.new(scatter.outputs['Image'],out.inputs['Image'])
