"""Small, editable Blender sets. Each rigid joint owns a mesh and paint layer.
Coordinates are in metres with Z up. The audience sits along negative Y.
"""
from functools import lru_cache
from math import cos, sin, tau, pi, sqrt

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Vector, Matrix
from mathutils.bvhtree import BVHTree

ZERO = (0, 0, 0)
X = (pi/2, 0, 0)
Y = (0, pi/2, 0)
FPS = 24


@lru_cache(None)
def paint(hex_code):
    def linear(c):
        return c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4
    return tuple(linear(int(hex_code[i:i+2], 16)/255) for i in (0, 2, 4))


@lru_cache(None)
def block(size, radius, segments):
    """Make one bevel template per size, with broad, flat faces."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = Vector([v.co[i]*size[i] for i in range(3)])
    if radius:
        radius = min(radius, min(size)*.489)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=radius, segments=segments,
                        affect='EDGES', profile=.5)
    bm.verts.index_update()
    points = [v.co.copy() for v in bm.verts]
    faces = [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    return points, faces


@lru_cache(None)
def rings(n, count, caps=True):
    faces = []
    for row in range(count-1):
        for i in range(n):
            a, b = row*n + i, row*n + (i+1) % n
            faces.append((a, b, b+n, a+n))
    if caps:
        faces += [tuple(reversed(range(n))), tuple(range((count-1)*n, count*n))]
    return faces


class Part:
    """One local pivot. Geometry is batched per joint to keep draw calls low."""
    def __init__(self, name, parent=None, at=ZERO, rot=ZERO, scale=1, finish='Paint'):
        self.points, self.faces, self.colors = [], [], []
        self.obj = bpy.data.objects.new(name, bpy.data.meshes.new(name))
        bpy.context.collection.objects.link(self.obj)
        if parent:
            self.obj.parent = parent.obj
        self.obj.location = at
        self.obj.rotation_euler = rot
        self.obj.scale = (scale,)*3 if isinstance(scale, (int, float)) else scale
        self.finish = finish
        parts.append(self)

    def key(self, frame, at=None, rot=None, scale=None):
        for attr, value in (('location', at), ('rotation_euler', rot), ('scale', scale)):
            if value is not None:
                if isinstance(value, (int, float)):
                    value = (value,)*3
                setattr(self.obj, attr, value)
                self.obj.keyframe_insert(data_path=attr, frame=frame)

    def add(self, points, faces, color, at=ZERO, rot=ZERO):
        start = len(self.points)
        m = Euler(rot).to_matrix() if isinstance(rot, tuple) else rot
        pos = Vector(at)
        self.points.extend(pos + m @ Vector(pt) for pt in points)
        self.faces.extend(tuple(start+i for i in f) for f in faces)
        self.colors.extend([paint(color)]*len(points))

    def box(self, at, size, color, bevel=.025, rot=ZERO, seg=2):
        self.add(*block(size, bevel, seg), color, at, rot)

    def turn(self, at, profile, color, n=20, rot=ZERO, pleat=0):
        """A lathed profile of (height, radius X, [radius Y, drift X, drift Y])."""
        points = []
        for z, rx, *rest in profile:
            ry, dx, dy = (rest + [0, 0])[:3] if rest else (rx, 0, 0)
            for i in range(n):
                t = tau*i/n
                k = 1 + pleat*cos(10*t)
                points.append((dx+k*rx*cos(t), dy+k*ry*sin(t), z))
        self.add(points, rings(n, len(profile)), color, at, rot)

    def oval(self, at, size, color, rot=ZERO, n=16, rows=None):
        rx, ry, rz = (size,)*3 if isinstance(size, (int, float)) else size
        steps = rows or n//2 + 1
        self.turn(at, [(rz*sin(t), rx*cos(t), ry*cos(t))
                       for t in ((i+.5)*pi/steps-pi/2 for i in range(steps))], color, n, rot)

    def cylinder(self, at, r, h, color, bevel=.015, rot=ZERO, n=20):
        d = min(r*.65, h*.35, bevel)
        profile = [(-h/2, r), (h/2, r)]
        if d:
            profile = [(-h/2,r-d), (-h/2+.3*d,r-.3*d), (-h/2+d,r),
                       (h/2-d,r), (h/2-.3*d,r-.3*d), (h/2,r-d)]
        self.turn(at, profile, color, n, rot)

    def stick(self, a, b, r, color, n=10):
        vec = Vector(b)-Vector(a)
        self.cylinder((Vector(a)+Vector(b))*.5, r, vec.length, color, 0,
                      vec.to_track_quat('Z','Y').to_matrix(), n)

    def line(self, pts, r, color, n=8):
        """Tube with parallel-transported cross sections, for seams and scrollwork."""
        pts = list(map(Vector, pts))
        points = []
        for j, p in enumerate(pts):
            tangent = (pts[min(len(pts)-1,j+1)]-pts[max(0,j-1)]).normalized()
            a = tangent.orthogonal().normalized() if not j else (a-tangent*a.dot(tangent)).normalized()
            b = tangent.cross(a)
            radius = r[j] if isinstance(r, list) else r
            for i in range(n):
                t = i*tau/n
                points.append(p + radius*(a*cos(t) + b*sin(t)))
        self.add(points, rings(n, len(pts)), color)

    def cut(self, outline, y, depth, color, at=ZERO, rot=ZERO):
        """Extrude a counterclockwise silhouette on the XZ plane."""
        n = len(outline)
        points = [(x, y+offset, z) for offset in (depth*.5, -depth*.5) for x,z in outline]
        self.add(points, rings(n, 2), color, at, rot)

    def build(self):
        mesh = self.obj.data
        mesh.from_pydata(self.points, [], self.faces)
        mesh.update()
        mesh.materials.append(surface(self.finish))
        mesh.polygons.foreach_set('use_smooth', np.ones(len(mesh.polygons), dtype=bool))
        # Face-area weighting keeps the ceramic edges rolled without pillowing walls.
        normals = np.empty((len(self.points), 3), dtype=np.float32)
        mesh.vertices.foreach_get('normal', normals.ravel())
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.normal_update()
        for v in bm.verts:
            if len(v.link_faces) and any(f.normal.dot(v.normal) < .94 for f in v.link_faces):
                vnormal = sum((f.normal*sqrt(f.calc_area()) for f in v.link_faces), Vector())
                normals[v.index] = vnormal.normalized()
        bm.free()
        mesh.normals_split_custom_set_from_vertices(normals.tolist())
        self.normals = normals


def curves(obj):
    """The procedural sets key one action slot on each moving piece."""
    from bpy_extras.anim_utils import action_get_channelbag_for_slot
    anim = obj.animation_data
    if anim and anim.action:
        bag = action_get_channelbag_for_slot(anim.action, anim.action_slot)
        if bag:
            yield from bag.fcurves


def linear(parts):
    """Follow sampled poses without overshooting a contact between samples."""
    for part in parts:
        for curve in curves(part.obj):
            for point in curve.keyframe_points:
                point.interpolation = 'LINEAR'
            curve.update()


def surface(name):
    if (material := bpy.data.materials.get(name)):
        return material
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Roughness'].default_value = .73
    c = m.node_tree.nodes.new('ShaderNodeVertexColor')
    c.layer_name = 'Glaze'
    c.location = (-510, 300)
    m.node_tree.links.new(c.outputs['Color'], b.inputs['Base Color'])
    if name == 'Light':
        m.node_tree.links.new(c.outputs['Color'], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = 2.3
    return m


parts = []


def reset(seconds):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    parts.clear()
    scene = bpy.context.scene
    scene.render.fps = FPS
    scene.frame_start, scene.frame_end = 1, seconds*FPS+1
    return scene


def frames(step=4):
    duration = bpy.context.scene.frame_end-1
    for f in range(0,duration+1,step):
        yield f+1, f*tau/duration


def finish(samples=10):
    """Bake short-range ambient occlusion into paint for the WebGL viewer.

    Trace rays in world space at the first pose. Moving figures are kept out of
    the set BVH so they don't leave a dark silhouette on the paving.
    """
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    fixed_vertices, fixed_faces = [], []
    for part in parts:
        part.build()
        o = part.obj
        while o and not o.animation_data:
            o = o.parent
        part.mobile = bool(o)
        if samples and not part.mobile:
            base = len(fixed_vertices)
            fixed_vertices.extend(part.obj.matrix_world @ p for p in part.points)
            fixed_faces.extend(tuple(base+i for i in f) for f in part.faces)
    bvh = BVHTree.FromPolygons(fixed_vertices, fixed_faces) if fixed_faces else None
    directions = []
    for i in range(samples):
        r, a = sqrt((i+.5)/samples), i*2.399963
        directions.append(Vector((r*cos(a), r*sin(a), sqrt(1-r*r))))
    for part in parts:
        mesh = part.obj.data
        if not part.points:
            continue
        glaze = np.ones((len(part.points),4),dtype=np.float32)
        glaze[:,:3] = part.colors
        if samples and part.finish != 'Light':
            # Treat a rigid animated part as its own occluder. Its highlights
            # move but the shadow under a cap or between curls stays put.
            if part.mobile:
                geometry = BVHTree.FromPolygons(part.points,part.faces)
                transform = Matrix.Identity(4)
                radius, offset, strength = .328, .0037, .74
            else:
                geometry = bvh
                transform = part.obj.matrix_world
                radius, offset, strength = .65, .008, .63
            normals = transform.to_3x3().inverted_safe().transposed()
            for i, vertex in enumerate(part.points):
                axis = (normals @ Vector(part.normals[i])).normalized()
                start = transform @ vertex + axis*offset
                orientation = axis.to_track_quat('Z','Y').to_matrix()
                shaded = 0.
                for d in directions:
                    distance = geometry.ray_cast(start, orientation @ d, radius)[3]
                    if distance is not None:
                        shaded += 1 - distance/radius
                glaze[i,:3] *= 1 - strength*shaded/samples
        layer = mesh.color_attributes.new(name='Glaze', type='BYTE_COLOR', domain='POINT')
        layer.data.foreach_set("color", glaze.ravel())
        mesh.color_attributes.active_color = layer
    bpy.context.view_layer.update()


def restore_mobile_paint():
    # Cycles computes these shadows physically when rendering the film.
    for part in parts:
        if part.mobile and part.points:
            glaze = np.ones((len(part.points),4),dtype=np.float32)
            glaze[:,:3] = part.colors
            part.obj.data.color_attributes['Glaze'].data.foreach_set("color", glaze.ravel())
    bpy.context.view_layer.update()
