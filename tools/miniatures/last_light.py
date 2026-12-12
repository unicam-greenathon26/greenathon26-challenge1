"""Fountain garden, lookout railing and Pip's book at the last stop."""
from math import cos, sin, tau, pi
from random import Random

from actors import GOLD, IVORY
from gardens import oak, hedge, pine, spire
from landmarks import keep, fontana
from model import Part, frames
from piazza import lantern, bench, bouquet
from ramblers import borders
from scenery import volume
from village import Street, paving

BOOK = (5.413,-14.108,1.142)
COVER = BOOK[2]+.234*1.127


def parapet():
    base = Part('Belvedere',at=(BOOK[0],BOOK[1],0))
    base.box((0,0,.108),(6.34,.944,.22),'C58B67',.042)
    for i in range(-4,5):
        x = i*.671
        base.turn((x,0,0),[(.186,.269),(.305,.264),(.317,.197),(.413,.151),
                  (.554,.103),(.75,.227),(.819,.21),(.887,.152),(.971,.211)],'F1CB9A',20)
    base.box((0,0,.915),(6.206,.771,.109),'CF976D',.027)
    base.box((0,0,1.041),(6.34,1.022,.202),'F6D6AD',.037)
    book = volume(base,(0,0,BOOK[2]),-.134,'2D708D',1.127)
    for side in (-1,1):
        book.box((side*.464,0,.234),(.013,.597,.007),GOLD,.002)
        book.box((0,side*.294,.234),(.928,.013,.007),GOLD,.002)
        for j in (-1,1):
            book.box((side*.44,j*.271,.234),(.057,.057,.008),GOLD,.002,(0,0,.785))
    book.box((.261,-.289,.233),(.136,.323,.012),'B94332',.002)
    book.box((.261,-.448,.121),(.136,.219,.009),'B33B31',.002,(pi/2,0,0))
    book.box((.261,-.453,.047),(.136,.01,.024),GOLD,.002)
    for i in range(2):
        bouquet(Part('Nasturtiums',base,(-1.07-1.11*i,.04,BOOK[2]),(0,0,2.4*i),.513+.288*i))


def lights():
    rng = Random(238)
    for i in range(73):
        point = Part('Firefly',finish='Light')
        point.oval((0,0,0),rng.uniform(.013,.031),rng.choice((IVORY,'FFE057')),n=7)
        x,y,z = rng.uniform(-12,10),rng.uniform(-13.25,.875),rng.uniform(.81,5.23)
        phase = rng.uniform(0,tau)
        for f,t in frames(4):
            glow = .52+.5*cos(t*3+phase)
            point.key(f,at=(x+.454*sin(t+phase),y+.651*cos(t+phase),
                      z+.321*cos(2*t+phase)),scale=max(.046,glow))


def garden():
    st = Street(723)
    paving((0,-6),(50,59))
    keep(Part('Rocca',at=(0,8,0),scale=4.875))
    fontana(Part('Fonte',at=(.232,-2.974,-.247),scale=3.27))
    for side in (-1,1):
        for i in range(5):
            x = side*st.rng.uniform(14,17)
            y = -24+6.11*i
            st.instance(oak if i%2 else pine,(x,y,0),side*i,st.rng.uniform(1.13,1.814))
            st.instance(spire,(x-side*2.415,y-2.712,0),i,st.rng.uniform(.78,1.33))
        for i in range(13):
            st.instance(hedge,(side*(10.65+.174*cos(i)),2-i*1.762,0),1.5,.882)
        for i in range(4):
            for j in range(4):
                st.instance(hedge,(side*(5.643+i*2.82),2.139-j*.636,0),.617*j,.771)
        for i in range(3):
            y = -2.874-6.403*i
            st.instance(bench,(side*8.367,y,0),-side*pi/2)
            st.instance(bouquet,(side*8.524,y+1.654,0))
            st.instance(lantern,(side*8.095,y-4.034,0),0,.895)
        for j in range(11):
            a = (j/10-.5)*1.937
            st.instance(bouquet,(side*5.527*cos(a),-6.998+5.527*sin(a),0),a,.717)
    terraces(st)
    doors(st)
    borders(st)
    parapet()
    lights()


def glaze():
    """Let highlights move across the water. Light the amber panes in the six lamps."""
    from model import paint, parts, surface

    water = surface('Fountain spray')
    tree = water.node_tree
    bsdf = tree.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = .079
    bsdf.inputs['IOR'].default_value = 1.333
    bsdf.inputs['Coat Weight'].default_value = .84
    bsdf.inputs['Transmission Weight'].default_value = .28
    tree.links.new(bsdf.inputs['Base Color'].links[0].from_socket,bsdf.inputs['Emission Color'])
    bsdf.inputs['Emission Strength'].default_value = .21
    noise = tree.nodes.new('ShaderNodeTexNoise')
    noise.location = (-690,0)
    noise.noise_dimensions = '4D'
    noise.inputs['Scale'].default_value = 13
    noise.inputs['Detail'].default_value = 3
    for f in (1,73,145):
        noise.inputs['W'].default_value = f*.0091
        noise.inputs['W'].keyframe_insert(data_path='default_value',frame=f)
    bump = tree.nodes.new('ShaderNodeBump')
    bump.location = (-351,46)
    bump.inputs['Strength'].default_value = .438
    bump.inputs['Distance'].default_value = .023
    tree.links.new(noise.outputs['Fac'],bump.inputs['Height'])
    tree.links.new(bump.outputs['Normal'],bsdf.inputs['Normal'])
    spray = [paint(c) for c in ('329BA7','59C9CE','88DEDF','CBFAE9','8BE6DC')]
    for part in parts:
        name = part.obj.name.split('.')[0]
        if name not in ('Lantern','Fontana','Jet','Cascade','Ripples','Spindrift'):
            continue
        lamp = name=='Lantern'
        tones = [paint('FFE798')] if lamp else spray
        mesh = part.obj.data
        mesh.materials.append(surface('Light') if lamp else water)
        for face in mesh.polygons:
            if name in ('Spindrift','Ripples') or part.colors[face.vertices[0]] in tones:
                face.material_index = 1


def doors(st):
    """Green shutters under the round arch, lit from either side."""
    leaves = Part('Rocca gate',at=(0,4.441,0))
    for side in (-1,1):
        for j in range(6):
            x = side*(.163+.298*j)
            h = 4.055+(1.812**2-x*x)**.5
            color = ('226264','2E6463','25605B')[j%3]
            leaves.box((x,0,h*.5),(.287,.072,h),color,.012,seg=1)
        for h in (.56,3.271,4.302):
            leaves.box((side*.912,-.088,h),(1.682,.097,.171),'253F42',.016)
            for x in (.189,.514,1.303,1.65):
                leaves.oval((x*side,-.144,h),.034,GOLD,n=8)
        leaves.oval((side*.341,-.137,2.214),(.151,.128,.151),GOLD)
        st.instance(lantern,(side*3.169,3.431,0),0,1.021)
        for j in (0,1):
            st.instance(bouquet,(side*(2.837+j*.604),2.886-j*.991,0),side*j,1.172)
    leaves.box((0,-.015,.057),(4.25,.78,.127),'ECCDA3',.024)


def terraces(st):
    """Extend the side gardens past the edge of the paving into the valley."""
    lawn = Part('Giardini')
    for s in (-1,1):
        lawn.box((18.58*s,-6,.021),(16.01,47,.242),'769541',.044)
        lawn.box((10.598*s,-6,.109),(.295,47,.324),'E6BF97',.044)
        for i in range(21):
            y = -25+2.069*i
            st.instance(hedge,(s*(19.23+st.rng.uniform(-1.6,1.89)),y,.116),
                        .441*i,st.rng.uniform(1.13,1.774))
        for i in range(7):
            st.instance(pine,(s*24,-22.49+i*6.86,0),s*i,st.rng.uniform(1.342,1.706))


def afterglow(scene,pool):
    """Separate the pool reflection from the amber light on the feathers."""
    import bpy
    from mathutils import Vector
    from aerial import bounce
    from paper_light import glow

    def receivers(name,root):
        group = bpy.data.collections.new(name)
        for obj in scene.objects[root].children_recursive:
            group.objects.link(obj)
        return group

    pool.light_linking.receiver_collection = receivers('Light on the water','Fonte')
    feathers = receivers('Light on Pip','Perch')
    rim = bounce('Last ray',(-.91,2.1,10.4),(-3.133,-14.125,5.61),4.5,1625,'FFD37F')
    rim.light_linking.receiver_collection = feathers
    edge = bpy.data.lights.new('Golden hour','SUN')
    edge.energy = 3.6
    edge.angle = .225
    edge.color = (1,.635,.21)
    edge.use_shadow = False
    sun = bpy.data.objects.new('Golden hour',edge)
    scene.collection.objects.link(sun)
    sun.rotation_euler = Vector((.134,-.91,-.365)).to_track_quat('-Z','Y').to_euler()
    sun.light_linking.receiver_collection = feathers
    glow(scene,.55,1.18,.182,name='Sunset')
