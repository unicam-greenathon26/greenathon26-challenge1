"""One owl performance in world space with physical take-off and landing anchors."""
from math import pi, radians
from mathutils import Quaternion, Vector

from actors import RED, Player
from aerial import DURATION, along
from companion import satchel
from model import Part, curves
from perching import anchor, BIRD_SCALE
from soaring import perform
from walker import breathe


CURB = .024


def glider(scene, size=.487, launch=1, touchdown=None):
    """The carrier follows the satchel up to release and then flies freely."""
    scene.frame_end = DURATION+1
    if launch > 1:
        bag,carrier = satchel()
        guide = Player(None,(0,-15,CURB),size/BIRD_SCALE,RED,0,pi)
        breathe(guide,planted=True)
        bag.obj.parent = guide.top.obj
        offset = Vector(anchor(scene.objects['Parchment']))
        facing = Quaternion((0,0,1),pi)
        carrier.obj.parent = None
        carrier.obj.scale = (size,)*3
        for tick in range(launch*4+1):
            f = tick/4
            scene.frame_set(int(f),subframe=f-int(f))
            pose = bag.obj.matrix_world
            carrier.key(f,at=pose @ offset,rot=(pose.to_quaternion() @ facing).to_euler())
    else:
        carrier = Part('Perch',scale=size)
    carrier.launch,carrier.touchdown = launch,touchdown
    return carrier


def fly(carrier, keys):
    """Each point has a frame, position in metres and pitch, bank, heading in degrees."""
    for f in range(keys[0][0],keys[-1][0]+1):
        # Hold the last point so a cubic tangent cannot carry the
        # feet through the book while Pip absorbs the landing.
        at = min(f,carrier.touchdown) if carrier.touchdown else f
        x,y,z,pitch,bank,heading = along(keys,at)
        carrier.key(f,at=(x,y,z),rot=tuple(map(radians,(pitch,bank,heading))))
    if carrier.launch>1:
        # Keep the first fast upstroke out of the last perched interval.
        for curve in curves(carrier.obj):
            for point in curve.keyframe_points:
                if point.co.x<carrier.launch:
                    point.interpolation = 'LINEAR'
            curve.update()
    perform(carrier,carrier.launch,carrier.touchdown)
