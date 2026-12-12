"""Verify the assembled crowd, the two drum parts and the flying paper."""
import bpy
import numpy as np

from mathutils import Vector

from actors import GOLD, INK, SUN
from check_performance import Surface, steps, title
from films import street_beats
from model import parts, paint

ACTORS = {'Festival guest','Applause','Coriandoli'}
STREET = {'Travertine','Traguardo','Rosa dei venti','Standard','Sossanta','Muralto','Di Mezzo'}


def cast(obj):
    while obj and title(obj) not in ACTORS:
        obj = obj.parent
    return obj


def percussion(name):
    """Measure the tip against the drumhead in the moving drummer's frame."""
    taps = []
    race = name=='race'
    tone = paint(GOLD if race else SUN)
    for p in parts:
        if title(p.obj)!=('Hand' if race else 'Drumstick') or tone not in p.colors:
            continue
        tip = np.array([v for v,c in zip(p.points,p.colors) if c==tone])
        drum = p.obj.parent.parent
        taps.append((p.obj,drum if race else drum.parent,tip))
    if len(taps)!=12:
        raise ValueError(f'{name}: expected six pairs of sticks')

    def contacts(frame):
        count = 0
        for stick,drum,tip in taps:
            mat = np.array(drum.matrix_world.inverted() @ stick.matrix_world)
            points = tip @ mat[:3,:3].T + mat[:3,3]
            x,y,z = points[points[:,2].argmin()]
            gap = z-(.99 if race else .223)
            if gap<0:
                raise ValueError(f'{stick.name} under the drumhead at {frame}')
            if gap<.0007:
                radius = np.hypot(x,y+(.398 if race else .562))
                if radius>(.278 if race else .37):
                    raise ValueError(f'{stick.name} missed the drum at {frame}')
                count += 1
        return count
    return contacts


def sightlines(scene,eyes,confetti,frame):
    """Check that the camera can still see the eyes through the paper."""
    origin = scene.camera.matrix_world.translation
    for target,point in eyes:
        direction = target.matrix_world @ point-origin
        length = direction.length
        for sheet in confetti:
            if (sheet.obj.matrix_world.translation-origin).dot(direction)>length**2+.13*length:
                continue
            if sheet.geometry().ray_cast(origin,direction,length)[0] is not None:
                raise ValueError(f'{sheet.obj.name} hides {target.name} at {frame}')


def check(scene,name):
    graph = bpy.context.evaluated_depsgraph_get()
    actors = [Surface(p) for p in parts if p.points and cast(p.obj)]
    stage = [Surface(p) for p in parts if p.points and title(p.obj) in STREET]
    meshes = actors+stage
    figures = [cast(p.obj) for p in meshes]
    # The body parts of a jointed figure share pivots. Compare distinct
    # actors, including each strip of paper, and each actor against the set.
    pairs = np.array([[i<j and a!=b for j,b in enumerate(figures)]
                     for i,a in enumerate(figures)])
    eyes = []
    for p in parts:
        if title(p.obj) not in ('Owl blink','Blink'):
            continue
        for sign in (-1,1):
            pupil = [v for v,c in zip(p.points,p.colors) if sign*v.x>0 and c==paint(INK)]
            if pupil:
                eyes.append((p.obj,sum(pupil,Vector())/len(pupil)))
    paper = np.array([p.name=='Coriandoli' for p in meshes])
    if name=='race' and (paper.sum()!=156 or len(eyes)!=8):
        raise ValueError('Missing paper or actors at the finish')
    cues = street_beats(name) if name in ('race','departure') else ()
    taps = percussion(name) if cues else None
    count = 0
    for frame in steps(scene,4):
        for p in meshes:
            p.pose(graph)
        lo = np.array([p.lo for p in meshes])
        hi = np.array([p.hi for p in meshes])
        valid = pairs.copy()
        for l,h in zip(lo.T,hi.T):
            overlap = h[:,None]>=l
            valid &= overlap & overlap.T
        hidden = paper & (hi[:,2]-lo[:,2]<.00001)
        valid[hidden,:] = valid[:,hidden] = False
        for i,j in zip(*np.where(valid)):
            meshes[i].check(meshes[j],f'{name} frame {frame}')
        if taps:
            contacts = taps(frame)
            if contacts!=(6 if frame-1 in cues else 0):
                raise ValueError(f'{name}: {contacts} drum contacts at frame {frame}')
            count += contacts
        if name=='race':
            visible = [meshes[j] for j in np.flatnonzero(paper & ~hidden)]
            if visible:
                sightlines(scene,eyes,visible,frame)
    paths = len(set(figures)-{None})
    print(f'{name}: {paths} clear trajectories, {count} drum contacts',flush=True)
