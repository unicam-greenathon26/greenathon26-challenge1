"""Check the Palio choreography on the authored Blender meshes before rendering."""
from itertools import combinations
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))

import chapters
from films import FPS, PALIO, SHOT_FRAMES
from model import finish, parts, reset

# Overlaps at the pivots are part of the design of the jointed figures.
JOINTS = (
    {'Drumstick','Cuff'}, {'Boot','Knee'}, {'Hip','Knee'}, {'Doublet','Hip'},
    {'Balance','Hip'}, {'Balance','Doublet'}, {'Balance','Knee'}, {'Balance','Boot'},
    {'Smile','Brows'}, {'Smile','Grin'}, {'Smile','Blink'},
    {'Doublet','Sleeve'}, {'Doublet','Smile'}, {'Ostrich plume','Smile'}, {'Cuff','Sleeve'},
)
FIGURES = {'Festival guest','Pip','Bonfire','Open book'}
EFFECTS = {'Flicker','Ember','Paper ribbon','Travelling stones'}


def title(obj):
    return obj.name.split('.')[0]


def owner(obj):
    while obj and title(obj) not in FIGURES:
        obj = obj.parent
    return obj


class Surface:
    """Transform the original vertices, taking deformed positions from the rig."""
    def __init__(self, part):
        self.obj = part.obj
        self.name = title(self.obj)
        self.owner = owner(self.obj)
        self.faces = part.faces
        self.points = np.asarray(part.points,dtype='f')
        self.rigged = hasattr(part,'rig')
        self.fixed = not part.mobile
        self.xyz = None

    def pose(self, graph):
        if self.fixed and self.xyz is not None:
            return
        if self.rigged:
            evaluated = self.obj.evaluated_get(graph)
            evaluated.data.vertices.foreach_get('co',self.points.ravel())
        matrix = np.array(self.obj.matrix_world)
        self.xyz = self.points @ matrix[:3,:3].T + matrix[:3,3]
        self.lo,self.hi = self.xyz.min(0),self.xyz.max(0)
        self.tree = None

    def geometry(self):
        if self.tree is None:
            self.tree = BVHTree.FromPolygons(self.xyz.tolist(),self.faces)
        return self.tree

    def check(self, other, where):
        if (self.lo>other.hi).any() or (self.hi<other.lo).any():
            return
        if self.geometry().overlap(other.geometry()):
            raise ValueError(f'{where}: {self.obj.name} crosses {other.obj.name}')


def independent(a,b):
    if a.owner != b.owner:
        # The lower edge of each cover rests inside the slot on the stand.
        return {a.name,b.name} != {'Gilt cover','The archive'}
    if not a.owner:
        return False
    if title(a.owner)=='Festival guest':
        return {a.name,b.name} not in JOINTS
    if title(a.owner)=='Open book':
        return a.rigged or b.rigged
    return False


def steps(scene, divisions=1, length=SHOT_FRAMES):
    for k in range(length*divisions):
        frame,frac = divmod(k,divisions)
        scene.frame_set(frame+1,subframe=frac/divisions)
        yield 1+k/divisions


def actors(scene, name, objects):
    graph = bpy.context.evaluated_depsgraph_get()
    pairs = [(a,b) for a,b in combinations(objects,2) if independent(a,b)]
    bodies = {body for pair in pairs for body in pair}
    for f in steps(scene):
        for body in bodies:
            body.pose(graph)
        for a,b in pairs:
            a.check(b,f'{name} frame {f:g}')
    print(f'{name}: checked {len(pairs)} pairs over {SHOT_FRAMES} poses',flush=True)


def slats(scene):
    from track import LAPS, ROWS
    road = [Surface(p) for p in parts if title(p.obj)=='Travelling stones']
    if len(road)!=ROWS or SHOT_FRAMES%LAPS:
        raise ValueError('Incomplete road or nonintegral loop')
    graph = bpy.context.evaluated_depsgraph_get()
    samples = 8
    for f in steps(scene,samples,SHOT_FRAMES//LAPS):
        for row in road:
            row.pose(graph)
        for i,row in enumerate(road):
            row.check(road[i-1],f'roller turn at frame {f:g}')
    print(f'road: {ROWS*samples*SHOT_FRAMES//LAPS} adjacent pairs clear',flush=True)


def reading_room(scene, objects):
    """Check all four page turns at quarter-frame intervals."""
    from folio import COLUMNS, ROWS, WIDTH, GUTTER
    from shots import direct, SHOTS
    direct(scene,'archivio')
    graph = bpy.context.evaluated_depsgraph_get()
    cut = SHOTS['archivio'][0][0]+1
    book = [p for p in objects if p.owner and title(p.owner)=='Open book']
    bird = [p for p in objects if p.owner and title(p.owner)=='Pip']
    pages = [p for p in book if p.rigged]
    if len(pages)!=2 or not bird:
        raise ValueError('Missing book or owl in archive')
    error = 0
    margin = 1
    for f in steps(scene,4):
        for p in objects:
            p.pose(graph)
        camera = scene.camera
        clip = np.array(camera.calc_matrix_camera(graph,x=1920,y=1080) @ camera.matrix_world.inverted())
        for p in pages:
            # Measure the flexible mid-surface. The outer and inner
            # skins naturally take different paths around the curl.
            sheet = p.xyz.reshape(2,COLUMNS+1,ROWS+1,3).mean(axis=0)
            widths = np.linalg.norm(np.diff(sheet,axis=0),axis=-1).sum(axis=0)
            error = max(error,abs(widths-(WIDTH-GUTTER)).max())
            for q in objects:
                if p!=q:
                    p.check(q,f'leaf at frame {f:g}')
        for p in book if f<cut else bird:
            # The close-up crops the body at the bottom of frame.
            # Keep the whole face in view and check wing room on each side.
            proj = p.xyz @ clip[:,:3].T + clip[:,3]
            xy = proj[:,:2]/proj[:,3:] * .5 + .5
            edge = min(xy[:,0].min(), 1-xy.max())
            if f<cut or p.name in {'Owl gaze','Owl blink','Wink'}:
                edge = min(edge,xy[:,1].min())
            if edge<.035 or proj[:,3].min()<=0:
                raise ValueError(f'frame {f:g}: cropped {p.obj.name}')
            margin = min(margin,edge)
    # Allow at most 0.02% strain from interpolation between the bones.
    if error/(WIDTH-GUTTER)>.0002:
        raise ValueError(f'paper width changed by {error:.6f} m')
    print(f'archive: paper error {error:.7f} m, margin {margin:.2%}',flush=True)


def podium(scene, objects):
    """Keep the ribbons off the face and the three standards free of each pole."""
    from shots import direct
    direct(scene,'spada')
    graph = bpy.context.evaluated_depsgraph_get()
    paper = [Surface(p) for p in parts if title(p.obj)=='Paper ribbon']
    base = next(p for p in objects if p.name=='The Palio')
    silk = [p for p in objects if p.name=='Standard']
    if len(paper)!=42 or len(silk)!=3:
        raise ValueError('Missing paper or silk')
    for f in steps(scene,4):
        for p in objects:
            p.pose(graph)
        camera = scene.camera
        view = camera.matrix_world.inverted()
        projection = camera.calc_matrix_camera(graph,x=1920,y=1080)
        def project(point):
            v = projection @ point.to_4d()
            return np.array([v.x,v.y*9/16])/v.w

        eye = view @ scene.objects['Blink'].matrix_world.translation
        face = project(eye)
        prior = []
        where = f'podium frame {f:g}'
        for p in paper:
            if p.obj.scale.x<.005:
                continue
            p.pose(graph)
            for other in objects+prior:
                p.check(other,where)
            prior.append(p)
            v = view @ p.obj.matrix_world.translation
            if v.z>eye.z-.08:
                offset = np.linalg.norm(project(v)-face)*(-eye.z)*18/camera.data.lens
                if offset<.81:
                    raise ValueError(f'{where}: {p.obj.name} hides the face')
        for p in silk:
            # Sleeves intentionally thread over the crossbar at the top.
            for i,_ in p.geometry().overlap(base.geometry()):
                if max(p.xyz[v,2] for v in p.faces[i])<3.913:
                    raise ValueError(f'{where}: snagged {p.obj.name}')
    print(f'podium: {len(paper)} ribbons, {len(silk)} standards clear',flush=True)


def check(name):
    scene = reset(SHOT_FRAMES//FPS)
    getattr(chapters,name)()
    finish(0)
    objects = [Surface(p) for p in parts if p.points and title(p.obj) not in EFFECTS]
    actors(scene,name,objects)
    if name=='spada':
        podium(scene,objects)
    if name=='archivio':
        reading_room(scene,objects)
    if name=='corsa':
        slats(scene)


if __name__ == '__main__':
    shots = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    for shot in shots or PALIO.shots:
        if shot not in PALIO.shots:
            raise ValueError(shot)
        check(shot)
