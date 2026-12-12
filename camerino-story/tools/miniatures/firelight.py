"""A looping emissive volume for the Cycles shot of the bonfire."""
from math import cos, sin, tau

import bpy

from model import block, paint

# Value of the heat field and its radiance across the flame.
SPECTRUM = [(0,'000000'),(.128,'C74103'),(.4,'FF8607'),(.709,'FFB22A'),(1,'FFE483')]


def flame_shader():
    mat = bpy.data.materials.new('The fire within')
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    link = tree.links.new

    def node(kind,x,y,name):
        n = tree.nodes.new('ShaderNode'+kind)
        n.location = (x,y)
        n.label = name
        return n

    def plug(value, port):
        if isinstance(value,bpy.types.NodeSocket):
            link(value,port)
        else:
            port.default_value = value

    def arithmetic(op,x,y,name,*values,vector=False):
        n = node('VectorMath' if vector else 'Math',x,y,name)
        n.operation = op
        for port,value in zip(n.inputs,values):
            plug(value,port)
        return n.outputs['Value' if op=='LENGTH' else 0]

    def ramp(x,y,name,data,source):
        n = node('ValToRGB',x,y,name)
        elements = n.color_ramp.elements
        elements.remove(elements[1])
        for i,(position,colour) in enumerate(data):
            point = elements.new(position) if i else elements[0]
            point.color = (*paint(colour),1)
        link(source,n.inputs[0])
        return n.outputs['Color']

    coords = node('TexCoord',-2650,254,'From the hearth').outputs['Object']
    xyz = node('SeparateXYZ',-2448,224,'Local height')
    link(coords,xyz.inputs[0])
    x,y,z = xyz.outputs

    # Embed height and time on a circle in four-dimensional noise. The
    # turbulence climbs continuously, even across the last-to-first frame.
    clock = node('Value',-2453,-61,'Updraft')
    for f in range(0,147):
        t = tau*(f-1)/144
        clock.outputs[0].default_value = -2*t+.123*sin(3*t)+.07*cos(7*t)
        clock.outputs[0].keyframe_insert('default_value',frame=f)
    phase = arithmetic('MULTIPLY_ADD',-2238,23,'Climbing wave',z,.768,clock.outputs[0])
    vertical = arithmetic('SINE',-2036,13,'Along the flame',phase)
    round_trip = arithmetic('COSINE',-2036,-186,'Across the flame',phase)
    lookup = node('CombineXYZ',-1823,147,'Fold height')
    for src,port in zip((x,y,vertical),lookup.inputs):
        link(src,port)
    noise = node('TexNoise',-1613,111,'Hot eddies')
    noise.noise_dimensions = '4D'
    for k,value in [('Scale',2.514),('Detail',2.427),('Roughness',.513),('Distortion',.407),
                    ('Vector',lookup.outputs[0]),('W',round_trip)]:
        plug(value,noise.inputs[k])

    # Disturb the centre line before measuring distance to the tapered core.
    offset = arithmetic('SUBTRACT',-1366,54,'Centre turbulence',noise.outputs['Color'],
                        (.5,.5,.5),vector=True)
    warp = arithmetic('MULTIPLY',-1162,62,'Sideways movement',offset,(.655,.721,0),vector=True)
    xy = arithmetic('MULTIPLY',-1601,381,'Cross section',coords,(1,1,0),vector=True)
    radial = arithmetic('ADD',-949,233,'Folded section',xy,warp,vector=True)
    radius = arithmetic('LENGTH',-745,223,'Radius',radial,vector=True)
    cut = arithmetic('MULTIPLY_ADD',-943,-128,'Taper',z,-.217,.566)
    boundary = arithmetic('SUBTRACT',-535,174,'Cone',cut,radius)
    coarse = arithmetic('MULTIPLY_ADD',-929,-394,'Licks of flame',noise.outputs['Fac'],1.206,-.603)
    heat = arithmetic('ADD',-307,224,'Heat',boundary,coarse)
    floor = arithmetic('MULTIPLY_ADD',-525,-177,'Coal bed',z,4.6,-.787)
    above = arithmetic('MINIMUM',-83,237,'Above the grate',heat,floor)
    power = arithmetic('MULTIPLY',143,163,'Flame profile',above,3.91)
    power.node.use_clamp = True
    hue = ramp(351,112,'From red edges to a golden heart',SPECTRUM,power)
    glow = arithmetic('MULTIPLY',651,14,'Firelight',hue,(14.68,16.,8.),vector=True)
    opacity = arithmetic('MULTIPLY',649,249,'Extinction',power,(3.12,3.61,4.33),vector=True)
    volume = node('VolumeCoefficients',899,263,'Glowing vapour')
    plug(opacity,volume.inputs['Absorption Coefficients'])
    plug((0,0,0),volume.inputs['Scatter Coefficients'])
    plug(glow,volume.inputs['Emission Coefficients'])
    link(volume.outputs[0],node('OutputMaterial',1192,137,'Radiance').inputs['Volume'])
    return mat


def light_hearth(scene):
    base = scene.objects['Bonfire']
    for child in base.children:
        if child.name.startswith('Flicker'):
            child.hide_render = True
    bounds = bpy.data.meshes.new('Convection')
    points,faces = block((2.25,2.25,3.47),0,1)
    bounds.from_pydata([(x,y,z+1.754) for x,y,z in points],[],faces)
    bounds.update()
    flame = bpy.data.objects.new('Column of fire',bounds)
    scene.collection.objects.link(flame)
    flame.parent = base
    flame.display_type = 'WIRE'
    bounds.materials.append(flame_shader())
    scene.cycles.volume_biased = True
    scene.cycles.volume_step_rate = .563


def light_wicks(scene):
    from paper_light import point
    flames = [o for o in scene.objects if o.name.startswith('Flicker')
              and o.parent and o.parent.name in ('The eve','The archive')]
    if not flames:
        return
    mat = bpy.data.materials.new('Wax and flame')
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    tex = tree.nodes.new('ShaderNodeTexCoord')
    tex.location = (-1052,81)
    xyz = tree.nodes.new('ShaderNodeSeparateXYZ')
    xyz.location = (-823,87)
    tree.links.new(tex.outputs['Generated'],xyz.inputs[0])
    ramp = tree.nodes.new('ShaderNodeValToRGB')
    ramp.location = (-599,112)
    elements = ramp.color_ramp.elements
    elements.remove(elements[1])
    for i,(z,tone) in enumerate([(0,'563A8F'),(.128,'FF7614'),(.359,'FFEB87'),
                                 (.542,'FFD037'),(.936,'FD6118'),(1,'DE3607')]):
        el = elements.new(z) if i else elements[0]
        el.color = (*paint(tone),1)
    tree.links.new(xyz.outputs['Z'],ramp.inputs[0])
    light = tree.nodes.new('ShaderNodeEmission')
    light.location = (-261,19)
    light.inputs['Strength'].default_value = 5.2
    tree.links.new(ramp.outputs[0],light.inputs[0])
    tree.links.new(light.outputs[0],tree.nodes.new('ShaderNodeOutputMaterial').inputs[0])
    for i,flame in enumerate(flames):
        flame.data.materials[0] = mat
        lit = point('Candlewick','FFAC47',1,.079,(0,0,.434))
        lit.parent = flame
        for f in range(0,147,2):
            t = tau*(f-1)/144
            lit.data.energy = 1.321+.19*cos(11*t+i)+.184*sin(17*t-i)
            lit.data.keyframe_insert(data_path='energy',frame=f)
