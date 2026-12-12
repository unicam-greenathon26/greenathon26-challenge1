"""An open book on a sloped reading cradle with two independent leaves."""
from math import cos, sin, pi
from pathlib import Path

import bpy
from mathutils import Quaternion

from actors import GOLD, IVORY, LEATHER, RED
from expressions import smooth
from films import LEAVES
from flex import Sheet
from model import frames, Part, X
from scenery import WOOD

SLOPE = .157
HEIGHT = .253
GUTTER = .025
WIDTH = 1.421
HALF = .719
RIBS = 20
COLUMNS, ROWS = RIBS*3, 12
PITCH = .0095
THICK = .003
PAPER = 'FFFAEF'


def progress(n, leaf):
    a,b,c,d = LEAVES[leaf]
    return smooth((n-a)/(b-a))-smooth((n-c)/(d-c))


def turn(page, leaf, skew, span):
    """The outside edge leads, then settles first on the other page block."""
    # Bend about a slightly oblique axis in the page. Rulings parallel
    # to this axis stay straight, as they do on a curled piece of paper.
    along = (-sin(skew),cos(skew),0)
    start = HALF*abs(sin(skew))+.031
    for f,t in frames(1):
        u = progress(f-1,leaf)
        bend = sin(pi*u)
        def angle(s):
            phase = u+(.354*s-.143)*bend
            return SLOPE+(pi-2*SLOPE)*(.5-.5*cos(pi*phase))
        hinge = angle(0)
        base = Quaternion((0,1,0),-hinge)
        middle = PITCH*(1-2*leaf)
        page.rig.location = (-middle*sin(hinge),0,HEIGHT+middle*cos(hinge))
        page.rig.keyframe_insert(data_path='location',frame=f)
        poses = []
        for j in range(RIBS):
            d = (j+.5)*span/RIBS
            s = max(0,(d-start)/(span-start))
            poses.append(base @ Quaternion(along,hinge-angle(s)))
        page.bend(f,poses)


def leaf(book, index):
    skew = .194 if index else -.165
    span = WIDTH*cos(skew)+HALF*abs(sin(skew))
    page = Sheet('Page turn',book,(0,0,HEIGHT),(span*cos(skew),span*sin(skew),0),RIBS)
    vertices,faces = [],[]
    # Enough rows to follow the oblique curl through the middle of
    # a print, including when seen almost edge-on.
    cols,rows = COLUMNS,ROWS
    stride = rows+1
    count = (cols+1)*stride
    for z in (THICK,-THICK):
        for i in range(cols+1):
            x = GUTTER+(WIDTH-GUTTER)*i/cols
            for j in range(rows+1):
                vertices.append((x,HALF*(2*j/rows-1),z))
    for i in range(cols):
        for j in range(rows):
            k = i*stride+j
            face = (k,k+stride,k+stride+1,k+1)
            faces.extend([face,tuple(v+count for v in reversed(face))])
    rim = [*range(0,count-stride,stride),*range(count-stride,count-1),
           *range(count-1,rows,-stride),*range(rows,0,-1)]
    for i,a in enumerate(rim):
        b = rim[i-1]
        faces.append((a,b,b+count,a+count))
    page.panels = (1+2*index,2+2*index)
    page.add(vertices,faces,PAPER)
    turn(page,index,skew,span)
    return page


def stand(base):
    # Two angled rails under the boards, anchored in the circular carpet.
    for sign in (-1,1):
        x = sign*.836
        for y in (-2.014,-1.167):
            z = .559+(y+1.619)*.35
            base.cylinder((x,y,(z+.136)/2),.061,z-.136,WOOD,.01)
            base.cylinder((x,y,.17),.094,.068,GOLD)
        base.box((x,-1.638,.579),(.168,1.44,.103),LEATHER,.027,(.342,0,0))


def boards(book):
    book.cylinder((0,0,.008),.153,1.543,LEATHER,.019,X)
    for y in (-.714,.711):
        book.cylinder((0,y,.008),.157,.056,GOLD,.012,X)
    for side in (-1,1):
        board = Part('Gilt cover',book,(0,0,HEIGHT),(0,-side*SLOPE,0))
        board.box((side*.761,0,-.268),(1.54,1.601,.132),LEATHER,.041)
        board.box((side*.756,0,-.199),(1.497,1.542,.033),GOLD,.015)
        # Edges of the gatherings make a fine stripe around the thicker block.
        for j in range(9):
            width = 1.407+.005*sin(2.42*j)
            board.box((side*.74,0,-.177+j*.018),(width,1.426+.001*(j%3),.02),
                      IVORY if j%2 else 'F9E2B6',.007,seg=1)
        board.box((side*.73,0,-.025),(1.41,1.444,.017),PAPER,.006,seg=1)
        # A printed endpaper just above each block of bound pages.
        paper = Part('Frontispiece',board,at=(0,0,-.0154))
        paper.panels = (0,) if side<0 else (5,)
        lo,hi = sorted([side*GUTTER,side*WIDTH])
        paper.add([(lo,-HALF,0),(hi,-HALF,0),(hi,HALF,0),(lo,HALF,0)],
                  [(0,1,2,3)],PAPER)
        for end in (-1,1):
            board.box((side*1.422,end*.716,-.273),(.191,.18,.146),GOLD,.033)
            board.oval((side*1.422,end*.715,-.335),.037,RED)
    book.line([(0,-.729,.218),(0,0,.228),(0,.735,.219)],.018,LEATHER)


def open_book(base):
    stand(base)
    return bind(Part('Open book',base,(0,-1.619,.544),(.342,0,0)))


def bind(book):
    boards(book)
    leaf(book,0)
    leaf(book,1)
    return book


def coordinates(part):
    """Keep the back readable when the sheet turns to the reader's left."""
    mesh = part.obj.data
    uv = mesh.uv_layers.new(name='Printing')
    for face in mesh.polygons:
        verso = face.normal.z < -.5
        panel = part.panels[int(verso)]
        for k in face.loop_indices:
            x,y,_ = mesh.vertices[mesh.loops[k].vertex_index].co
            u = (abs(x)-GUTTER)/(WIDTH-GUTTER)
            v = .5*(y/HALF+1)
            if verso or x<0:
                u = 1-u
            if abs(face.normal.z)<.5:
                # The narrow cut edges show the unprinted paper stock.
                u,v = .02,.02
            # The blank margins isolate adjacent pages even on mip levels.
            uv.data[k].uv = ((panel%3+.006+.988*u)/3, (1-panel//3+.006+.988*v)/2)


def illuminate(parts):
    """Use one packed print and metallic plate for all six illustrations."""
    mat = bpy.data.materials.new('Miniature painting')
    mat.use_nodes = True
    tree = mat.node_tree
    link = tree.links.new
    shader = tree.nodes['Principled BSDF']

    def plate(name, pos, space):
        image = bpy.data.images.load(str(Path(__file__).with_name(name)))
        image.colorspace_settings.name = space
        image.pack()
        image.filepath = '//'+name
        node = tree.nodes.new('ShaderNodeTexImage')
        node.image = image
        node.location = pos
        return node.outputs['Color']

    link(plate('almanac.png',(-724,430),'sRGB'),shader.inputs['Base Color'])
    metal = tree.nodes.new('ShaderNodeSeparateColor')
    metal.location = (-365,-68)
    link(plate('almanac-gold.png',(-724,-27),'Non-Color'),metal.inputs['Color'])
    link(metal.outputs['Green'],shader.inputs['Roughness'])
    link(metal.outputs['Blue'],shader.inputs['Metallic'])
    for part in parts:
        if hasattr(part,'panels'):
            coordinates(part)
            part.obj.data.materials[0] = mat
