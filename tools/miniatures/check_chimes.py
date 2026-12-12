"""Check both Duomo bell tracks, down to the strike against the sound bow."""
import bpy

from check_performance import Surface, steps, title
from chimes import PEAL, TRAVEL
from duomo import tower
from films import BELLS, FPS, SHOT_FRAMES
from model import Part, reset, parts, finish


def check(concert):
    frames = SHOT_FRAMES if concert else 8*FPS
    scene = reset(frames//FPS)
    base = Part('Duomo')
    for side in (-1,1):
        tower(base,side,concert)
    finish(0)
    graph = bpy.context.evaluated_depsgraph_get()
    walls = [Surface(p) for p in parts if title(p.obj) in ('Campanile','Belfry arcade')]
    shells = [Surface(p) for p in parts if title(p.obj)=='Campana']
    tongues = [Surface(p) for p in parts if title(p.obj)=='Battaglio']
    for p in walls:
        p.pose(graph)
    for f in steps(scene,4,frames):
        where = f'belfry frame {f:g}'
        for p in shells+tongues:
            p.pose(graph)
            for wall in walls:
                p.check(wall,where)
        for shell,tongue in zip(shells,tongues,strict=True):
            shell.check(tongue,where)
            if abs(tongue.obj.rotation_euler.y)>TRAVEL+1e-6:
                raise ValueError(f'{where}: clapper overtravel')
    cues = [(c.at*FPS,c.side) for c in BELLS] if concert else PEAL
    gaps = []
    for frame,side in cues:
        scene.frame_set(1+int(frame),subframe=frame%1)
        i = 0 if side==-1 else 1
        shell,tongue = shells[i],tongues[i]
        for p in shell,tongue:
            p.pose(graph)
        shell.check(tongue,f'strike {frame:g}')
        # Exclude the hinge. Only contacts near the bottom of the bell count.
        gap = min(shell.geometry().find_nearest(pt)[3]
                  for pt,local in zip(tongue.xyz,tongue.points) if local[2]<-.2)
        if not .0001 < gap < .00025:
            raise ValueError(f'{tongue.obj.name} missed at {frame:g} by {gap*1000:.3f} mm')
        gaps.append(round(gap*1000,3))
    print(f'{frames*4} clear bell poses per tower, gaps in mm {gaps}',flush=True)
