"""Four performances for Pip, on a stack of books at each walking stop."""
from math import atan2, cos, hypot, sin, tau

import bpy
from mathutils import Euler, Matrix, Vector

from companion import anatomy, shoulder
from expressions import gesture, smooth
from fountain import FALL, OUTLETS, advance, stagger
from model import frames, linear, Part
from perching import Foot
from plumage import iris, speckles
from reader import eyelid, lid

# Starting yaw, blink centres, side of the final wink.
CUES = {
    'palazzo': (-.179,(18,52,134,158),1),
    'santamaria': (.076,(35,60,117,166),-1),
    'rocca': (-.218,(15,49,116,143),1),
    'duomo': (.168,(11,64,114,165),-1),
}


def glance(site,n):
    """Choose a target in the other actor's coordinates for each thought."""
    stage = bpy.context.scene
    def point(name,at=(0,0,0)):
        return stage.objects[name].matrix_world@Vector(at)

    if site=='palazzo':
        return gesture(n,15,160,14),point('Macaone')
    if site=='duomo':
        notice = gesture(n,5,56,11)+gesture(n,67,112,14)+gesture(n,132,165,11)
        # Watch the beak, including the dip to pick up a crumb.
        return notice,point('Colombino.001',(0,-.167,.093))
    if site=='santamaria':
        if n<109:
            return gesture(n,60,109,14),point('Swift.001')
        return gesture(n,113,179,15),point('Swift')
    # Watch a stream near the front, then the one behind it. Hold on the
    # ripple after each fall rather than following the bead back to the rim.
    spout,cycle = (8,1) if n<78 else (7,4)
    start = 24*cycle+stagger(spout)
    r,z = advance(min(FALL,max(0,n-start))/stage.render.fps)
    angle = tau*spout/OUTLETS
    return gesture(n,start-12,start+35,11),point('Fontana',(r*cos(angle),r*sin(angle),z))


def direction(target,attention,body,angles,neck,roll,t):
    """Express a world-space sightline in the moving shoulder frame."""
    ray = Euler(angles).to_matrix().transposed()@(target-body)-neck
    yaw = atan2(ray.x,-ray.y)
    pitch = -atan2(ray.z,hypot(ray.x,ray.y))
    # Ease back to the audience after the movement. Allow a small
    # inquisitive tilt without moving the sightline.
    rest = 1-attention
    return (rest*(-.153+.046*cos(4*t))+attention*pitch,roll,
            rest*(-.056+.104*sin(2*t))+attention*yaw)
