"""One owl performance in world space with physical take-off and landing anchors."""
from math import pi, radians
from mathutils import Quaternion

from actors import RED, Player
from aerial import DURATION, along
from companion import clips, anatomy, animate
from model import Part, parts
from studio import stash
from walker import breathe


def glider(scene, size=.487, launch=1, touchdown=None):
    """Start with an empty four-second scene, then stretch the edit to six seconds."""
    if launch > 1:
        bag,carrier = clips()
    else:
        carrier = Part('Perch',scale=size)
        bird = anatomy(carrier)
        animate(bird,False)
        stash('idle')
        animate(bird,True)
        stash('flight')
    for part in parts:
        data = part.obj.animation_data
        if data:
            # Centre-of-frame shutters sample before frame one. Always provide
            # a real pose there, including the first wing beat in a flying shot.
            idle = data.nla_tracks['idle'].strips[0]
            idle.extrapolation = 'HOLD'
            idle.repeat = 2
            flight = data.nla_tracks['flight']
            flight.mute = False
            strip = flight.strips[0]
            strip.frame_start = launch if launch > 1 else launch-96
            strip.repeat = 2 if launch > 1 else 3
            if launch > 1:
                strip.blend_in = 12
            if touchdown:
                strip.frame_end = touchdown
                strip.blend_out = 17
    scene.frame_end = DURATION+1
    if launch > 1:
        guide = Player(None,(0,-15,.025),size/.484,RED,0,pi)
        breathe(guide)
        bag.obj.parent = guide.top.obj
        offset = carrier.obj.location.copy()
        facing = Quaternion((0,0,1),pi)
        carrier.obj.parent = None
        carrier.obj.scale = (size,)*3
        for f in range(1,launch+1):
            # Track the live breathing and torso tilt until the talons release.
            scene.frame_set(f)
            pose = bag.obj.matrix_world
            carrier.key(f,at=pose @ offset,rot=(pose.to_quaternion() @ facing).to_euler())
    return carrier


def fly(carrier, keys):
    """Each point has a frame, position in metres and pitch, bank, heading in degrees."""
    for f in range(keys[0][0],keys[-1][0]+1):
        x,y,z,pitch,bank,heading = along(keys,f)
        carrier.key(f,at=(x,y,z),rot=tuple(map(radians,(pitch,bank,heading))))
