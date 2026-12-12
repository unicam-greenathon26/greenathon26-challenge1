"""Editable Cycles materials for the tabletop projects in the workshop ZIP."""
from math import tau

import numpy as np

from finishes import CLOTH, IRIDESCENT, OAK, PAPER
from model import surface

# Name, roughness, metallic, sheen, grain frequency, relief and dye strength.
SWATCHES = [
    ('Fired clay', .69, 0, 0, 96, .0019, .145),
    ('Linen', .83, 0, .34, 16/.51, .0031, .23),
    ('Brass', .33, .50, 0, 164, .0003, .04),
    ('Turned oak', .52, 0, 0, 11/.96, .0034, .44),
    ('Leather', .47, 0, 0, 66, .0028, .26),
    ('Polished glass', .22, 0, 0, 0, 0, 0),
    ('Down', .86, 0, .26, 137, .0027, .23),
    ('Book paper', .81, 0, 0, 115, .0011, .13),
    ('Enamel', .33, .05, 0, 150, .0005, .04),
    ('Iridescent neck', .41, .18, .24, 132, .0009, .073),
]


def swatch(kind):
    name,rough,metal,sheen,frequency,depth,dye = SWATCHES[kind]
    mat = surface(name)
    tree = mat.node_tree
    link = tree.links.new
    shader = tree.nodes['Principled BSDF']
    shader.inputs['Roughness'].default_value = rough
    shader.inputs['Metallic'].default_value = metal
    shader.inputs['Sheen Weight'].default_value = sheen
    shader.inputs['Sheen Roughness'].default_value = .68
    if not depth:
        return mat

    def node(label,x,y):
        n = tree.nodes.new('ShaderNode'+label)
        n.location = (x,y)
        return n

    point = node('TexCoord', -1350, 0).outputs['Object']
    if kind in (OAK, CLOTH):
        def wave(axis,y):
            w = node('TexWave',-986,y)
            w.bands_direction = axis
            w.inputs['Scale'].default_value = tau*frequency/20
            w.inputs['Distortion'].default_value = 4.92 if kind==OAK else .39
            w.inputs['Detail Scale'].default_value = .041 if kind==OAK else 1.27
            link(point,w.inputs['Vector'])
            return w.outputs['Fac']
        texture = wave('Z',21)
        if kind == CLOTH:
            crossing = node('Math',-644,-107)
            crossing.operation = 'MULTIPLY'
            link(texture,crossing.inputs[0])
            link(wave('X',-425),crossing.inputs[1])
            texture = crossing.outputs[0]
    else:
        n = node('TexNoise',-955,-126)
        n.inputs['Scale'].default_value = frequency
        n.inputs['Detail'].default_value = 2.
        link(point,n.inputs['Vector'])
        texture = n.outputs['Fac']

    bump = node('Bump',-258,-168)
    bump.inputs['Strength'].default_value = .42
    bump.inputs['Distance'].default_value = depth
    link(texture,bump.inputs['Height'])
    link(bump.outputs['Normal'],shader.inputs['Normal'])

    pigment = shader.inputs['Base Color'].links[0].from_socket
    tint = node('MixRGB',-253,295)
    tint.blend_type = 'MULTIPLY'
    tint.inputs[0].default_value = dye*.56
    link(pigment,tint.inputs[1])
    link(texture,tint.inputs[2])
    pigment = tint.outputs[0]
    if kind == IRIDESCENT:
        # Match the tabletop's oblique violet-to-green colour change.
        separate = node('SeparateXYZ',-16,293)
        link(pigment,separate.inputs[0])
        swap = node('CombineXYZ',162,293)
        for i,j in enumerate((1,0,2)):
            link(separate.outputs[i],swap.inputs[j])
        angle = node('LayerWeight',163,504)
        glint = node('MixRGB',377,365)
        link(angle.outputs['Facing'],glint.inputs[0])
        link(pigment,glint.inputs[1])
        link(swap.outputs[0],glint.inputs[2])
        shader.location.x = 630
        tree.nodes.get('Material Output').location.x = 970
        pigment = glint.outputs[0]
    link(pigment,shader.inputs['Base Color'])
    return mat


def fibre(mat):
    """Fix the grain in the sheet's UV space as each fold rolls over."""
    tree = mat.node_tree
    link = tree.links.new
    uv = tree.nodes.new('ShaderNodeTexCoord')
    uv.location = (-1379,-418)
    size = tree.nodes.new('ShaderNodeVectorMath')
    size.location = (-1134,-418)
    size.operation = 'MULTIPLY'
    size.inputs[1].default_value = (4.24,2.91,1)
    link(uv.outputs['UV'],size.inputs[0])
    noise = tree.nodes.new('ShaderNodeTexNoise')
    noise.location = (-839,-441)
    noise.inputs['Scale'].default_value = SWATCHES[PAPER][4]
    link(size.outputs[0],noise.inputs['Vector'])
    bump = tree.nodes.new('ShaderNodeBump')
    bump.location = (-336,-371)
    bump.inputs['Strength'].default_value = .42
    bump.inputs['Distance'].default_value = SWATCHES[PAPER][5]
    link(noise.outputs['Fac'],bump.inputs['Height'])
    link(bump.outputs['Normal'],tree.nodes['Principled BSDF'].inputs['Normal'])


def dress(scene):
    """Expand the game's compact face codes into named, editable material slots."""
    library = {}
    for obj in scene.objects:
        if obj.type != 'MESH' or not (layer := obj.data.attributes.get('_FINISH')):
            continue
        mesh = obj.data
        original = mesh.materials[0]
        if original.name == 'Miniature painting':
            if original.name not in library:
                fibre(original)
                library[original.name] = original
            continue
        codes = np.empty(len(layer.data),dtype=np.float32)
        layer.data.foreach_get('value',codes)
        first = np.empty(len(mesh.polygons),dtype=np.int32)
        mesh.polygons.foreach_get('loop_start',first)
        vertices = np.empty(len(mesh.loops),dtype=np.int32)
        mesh.loops.foreach_get('vertex_index',vertices)
        unique,slots = np.unique(codes[vertices[first]],return_inverse=True)
        mesh.materials.clear()
        for code in map(int,unique):
            if code not in library:
                library[code] = swatch(code)
            mesh.materials.append(library[code])
        mesh.polygons.foreach_set('material_index',slots.astype(np.int32))
    if library:
        from cinema import closeups
        closeups(scene)
        scene.cycles.samples = 48
        scene.cycles.adaptive_threshold = .016
    return library


def tabletop(scene, name):
    """Style a standalone project or a still, preserving its transparent sky."""
    if not dress(scene):
        return
    if name in ('vigilia','archivio'):
        from firelight import light_wicks
        light_wicks(scene)
    if name == 'vigilia':
        from firelight import light_hearth
        light_hearth(scene)
        scene.objects['Firelight'].data.energy = 108


def carpet(scene):
    """Turn the weft onto the paving. Dyed wool reflects a coloured grazing light."""
    runner = scene.objects['Traguardo']
    slot = next(s for s in runner.material_slots if s.material.name=='Linen')
    mat = slot.material.copy()
    slot.material = mat
    mat.name = 'Woven carpet'
    tree = mat.node_tree
    shader = tree.nodes['Principled BSDF']
    shader.inputs['Sheen Weight'].default_value = .18
    shader.inputs['Roughness'].default_value = .89
    tree.links.new(shader.inputs['Base Color'].links[0].from_socket,shader.inputs['Sheen Tint'])
    for node in tree.nodes:
        if node.type == 'TEX_WAVE':
            node.inputs['Scale'].default_value *= 2.67
            if node.bands_direction == 'Z':
                node.bands_direction = 'Y'
        if node.type == 'BUMP':
            node.inputs['Distance'].default_value = .00135


def dress_flight(scene):
    """Use the tabletop finishes for Pip, the festival cast and their textiles.
    Preserve the atmospheric ramps, paving shaders and garden water separately.
    """
    from finishes import mark_finishes
    from model import parts
    costume = {
        'Pip','Grip','Owl gaze','Owl blink','Wink','Flight feather','Primary feathers','Tail fan',
        'Smile','Grin','Brows','Blink','Ostrich plume','Doublet','Hip','Knee','Balance',
        'Cuff','Boot','Sleeve','Drumstick','Hand','Face','Applause','Gaze','Satchel',
        'Parchment','Bound volume','Standard','Bunting','Traguardo','Coriandoli',
        'Sossanta','Muralto','Di Mezzo','Campana','Battaglio','Tolling bell',
    }
    mark_finishes(p for p in parts if p.obj.name.split('.')[0] in costume)
    if not dress(scene):
        raise ValueError('No material slots on the flight cast')
    if 'Traguardo' in scene.objects:
        carpet(scene)
