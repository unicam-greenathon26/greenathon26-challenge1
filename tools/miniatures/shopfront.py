"""An oak shop window, a striped shade and a swinging shop sign."""
from math import pi, sin, cos, atan, hypot
import bpy
from model import X, Y, Part, frames

BRASS, INK, MILK = 'F2B84A', '302A38', 'FFF0CA'
OAK, WOOD, PALE = '693526', '9D512D', 'DB8853'


def lettering(p, word, z, *, y=-.339, size=.279, depth=.013, color=MILK):
    # Triangulate the built-in typeface into the brass trim, keeping the
    # whole window as a single draw. No font files travel with the set.
    curve = bpy.data.curves.new('Shop name', 'FONT')
    curve.body, curve.align_x, curve.align_y = word, 'CENTER', 'CENTER'
    curve.size, curve.extrude, curve.space_character = size, depth, 1.14
    curve.resolution_u = 3
    label = bpy.data.objects.new('Lettering', curve)
    bpy.context.collection.objects.link(label)
    bpy.context.view_layer.update()
    shape = label.to_mesh()
    p.add([tuple(v.co) for v in shape.vertices], [tuple(f.vertices) for f in shape.polygons],
          color, (0,y,z), X)
    label.to_mesh_clear()
    bpy.data.objects.remove(label,do_unlink=True)
    bpy.data.curves.remove(curve)


def stall(name, colour, x):
    p = Part(name, at=(x,0,0))
    p.box((0,-.424,-.042),(2.43,.948,.374),'CCA47F',.029,seg=1)
    p.box((0,-.209,1.598),(2.224,.156,3.051),OAK,.033,seg=1)
    p.box((0,-.298,1.489),(1.953,.045,2.079),'59312E',0)
    # Backlit recesses in three shades of honey under the shelves.
    for i,z in enumerate([.66,1.21,1.76]):
        p.box((0,-.325,z+.206),(1.833,.036,.499),('AC5337','C7703D','DE894D')[i],0)
        p.box((0,-.574,z-.057),(2.076,.538,.108),WOOD,.019,seg=1)
        p.box((0,-.84,z-.048),(2.073,.028,.044),PALE,0)
        p.box((0,-.347,z+.429),(1.749,.024,.044),'FFBA56',0)
    for side in (-1,1):
        p.box((side*.974,-.534,1.415),(.115,.438,1.737),OAK,.013,seg=1)
        p.box((side*.974,-.774,1.413),(.136,.102,1.814),colour,.019,seg=1)
        for z in (.596,2.198):
            p.box((side*.974,-.794,z),(.202,.112,.072),BRASS,.014,seg=1)
    p.box((0,-.519,.356),(2.146,.681,.488),colour,.016,seg=1)
    p.box((0,-.837,.532),(2.161,.089,.057),BRASS,.01,seg=1)
    for j in range(5):
        p.box(((j-2)*.392,-.858,.312),(.349,.058,.254),OAK,.012,seg=1)
        p.box(((j-2)*.392,-.893,.312),(.275,.055,.186),WOOD,.015,seg=1)
    p.box((0,-.47,2.286),(2.227,.622,.139),WOOD,.021,seg=1)
    p.box((0,-.302,3.086),(2.285,.074,.372),colour,.025,seg=1)
    for z in (2.901,3.278):
        p.box((0,-.309,z),(2.295,.114,.044),BRASS,.008,seg=1)
    lettering(p,name.upper(),3.09)
    return p


def canopy(p, colour, phase):
    # Cantilevered cloth with a free bottom edge. The hem pivots on the rod.
    start, drop, length = 2.865, .389, .976
    rod = start-drop
    shade = Part('Scallops', p, at=(0,-1.272,rod))
    for j in range(9):
        x = (j-4)*.269
        tint = MILK if j%2 else colour
        p.box((x,-.784,start-drop/2),(.271,hypot(length,drop)+.021,.061),
              tint,.01,(atan(drop/length),0,0),seg=1)
        arc = [(x-.134*cos(a*pi/8),-.119-.111*sin(a*pi/8)) for a in range(9)]
        shade.cut([(x-.134,.018),*arc,(x+.134,.018)], 0, .048, tint)
        shade.box((x,-.025,-.091),(.269,.009,.019),BRASS,0)
    for f,t in frames(3):
        shade.key(f,rot=(-.031+.105*sin(t*4+phase)+.041*sin(7*t+phase),0,0))
    for side in (-1,1):
        x = side*1.133
        p.stick((x,-.216,1.98),(x,-1.254,rod),.026,INK,n=6)
        p.oval((x,-1.267,rod),.056,BRASS,n=8)
    p.stick((1.071,-.1,3.316),(1.071,-1.757,3.316),.035,INK,n=7)
    p.stick((1.071,-.25,2.906),(1.071,-.77,3.316),.035,INK,n=7)
    p.oval((1.071,-1.783,3.316),.068,BRASS,n=8)
    sign = Part('Hanging sign',p,(1.071,-1.368,3.316))
    for side in (-1,1):
        sign.stick((0,side*.132,0),(0,side*.132,-.228),.017,INK,n=5)
    for r,w,c in [(.311,.086,INK),(.286,.104,BRASS),(.255,.119,colour)]:
        sign.cylinder((0,0,-.436),r,w,c,.01,Y,24)
    for f,t in frames(2):
        sign.key(f,rot=(0,.132*sin(3*t+phase)+.057*sin(5*t-phase),0))
    return sign
