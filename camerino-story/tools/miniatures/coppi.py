"""Directional channels and colour variation on Camerino's clay roof tiles."""
import numpy as np


def eave_coordinates(edges, triangles):
    """Align the channels with the nearest segment of the eaves.

    Each triangle gets independent corners. Rows can change direction at
    a hip without stretching the last tile all the way across the roof.
    """
    sides = np.roll(edges,-1,axis=0)-edges
    lengths = np.linalg.norm(sides,axis=1).clip(min=.001)
    along = sides/lengths[:,None]
    centre = triangles.mean(axis=1)
    d = centre[:,None]-edges
    foot = np.clip((d*along).sum(axis=2),0,lengths)
    index = ((d-foot[...,None]*along)**2).sum(axis=2).argmin(axis=1)
    tangent = along[index,None]
    delta = triangles-edges[index,None]
    u = (delta*tangent).sum(axis=2)
    v = (delta*tangent[...,::-1]*(-1,1)).sum(axis=2)
    return np.stack((u,v),axis=-1).reshape(-1,2)


def clay(mesh, coordinates):
    uv = mesh.uv_layers.new(name='Eaves')
    values = np.concatenate(coordinates,axis=0).astype(np.float32)
    assert len(mesh.loops)==len(values)
    uv.uv.foreach_set('vector',values.ravel())
    tree = mesh.materials[0].node_tree
    def node(kind, x, y):
        n = tree.nodes.new('ShaderNode'+kind)
        n.location = (x,y)
        return n

    shader = tree.nodes['Principled BSDF']
    glaze = next(n for n in tree.nodes if n.type == 'VERTEX_COLOR')
    coords = node('UVMap', -1150, -50)
    coords.uv_map = 'Eaves'
    brick = node('TexBrick', -900, -20)
    brick.offset = 0
    brick.inputs['Color1'].default_value = (.77,.68,.59,1)
    brick.inputs['Color2'].default_value = (1.21,1.31,1.14,1)
    brick.inputs['Mortar'].default_value = (.38,.26,.23,1)
    brick.inputs['Scale'].default_value = 1
    brick.inputs['Brick Width'].default_value = .406
    brick.inputs['Row Height'].default_value = .57
    brick.inputs['Mortar Size'].default_value = .024
    brick.inputs['Mortar Smooth'].default_value = .56
    tree.links.new(coords.outputs[0], brick.inputs['Vector'])
    colour = node('MixRGB', -310, 161)
    colour.blend_type = 'MULTIPLY'
    colour.inputs[0].default_value = .74
    tree.links.new(glaze.outputs[0], colour.inputs[1])
    tree.links.new(brick.outputs['Color'], colour.inputs[2])
    tree.links.new(colour.outputs[0], shader.inputs['Base Color'])
    wave = node('TexWave', -894, -505)
    wave.bands_direction = 'X'
    wave.inputs['Scale'].default_value = 2*np.pi/(.406*20)
    tree.links.new(coords.outputs[0], wave.inputs['Vector'])
    bump = node('Bump', -323, -291)
    bump.inputs['Strength'].default_value = .48
    bump.inputs['Distance'].default_value = .048
    tree.links.new(wave.outputs[0],bump.inputs['Height'])
    tree.links.new(bump.outputs[0],shader.inputs['Normal'])
