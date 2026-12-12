"""Ankle motion and reversible rear toes for the two landing surfaces."""
from math import cos, sin

from actors import GOLD, SUN
from model import Part

# The roll sits in the satchel's local space. The carrier is smaller than
# the bag so that Pip fits on the exposed end, clear of the leather ties.
PARCHMENT_RADIUS = .103
BIRD_SCALE = .484
YAW = -.249
STATION = -.5256


class Foot(Part):
    def __init__(self, parent, side, launch):
        super().__init__('Grip',parent)
        self.side = side
        self.launch = launch
        self.oval((0,0,.112),(.079,.074,.094),'DC8129',n=16)
        self.oval((0,0,.147),(.093,.095,.073),'DF8834',n=16)
        # Two long toes face forward and two wrap around the far side.
        for toe in (-1,1):
            for forward in (-1,1):
                reach = (.094 if forward<0 else .071)*(.958 if toe==side else 1)
                x = toe*.044
                y = forward*reach*.88
                self.oval((x,y,.046),(.044,reach,.046),GOLD,(0,0,-.139*toe*forward),n=18)
                self.oval((1.02*x,1.53*y,.047),(.036,.039,.037),'EF962B',n=14)
                self.oval((.98*x,1.31*y,.077),(.019,.023,.009),SUN,n=10)
        # Put the lowest ring on the contact plane, allowing only for shading.
        base = min(v.z for v in self.points)-.00086
        for v in self.points:
            v.z -= base

    def build(self):
        super().build()
        if self.launch<=1:
            return
        self.obj.shape_key_add(name='Flat toes')
        grasp = self.obj.shape_key_add(name='Grip the rolled map')
        r = PARCHMENT_RADIUS/BIRD_SCALE
        for point in grasp.data:
            x,y,z = point.co
            arc = y/r
            point.co = x,(r+z)*sin(arc),(r+z)*cos(arc)-r
        for f,value in [(1,1),(self.launch,1),(self.launch+5,0)]:
            grasp.value = value
            grasp.keyframe_insert(data_path='value',frame=f)

    def settle(self, f, tucked, rise, reach):
        """Lift after release and extend the ankle ahead of touchdown."""
        s = self.side
        if self.launch>1:
            yaw = YAW
            x,y = s*.148*cos(yaw),s*.148*sin(yaw)
        else:
            yaw = .063*s
            x,y = .152*s,-.073
        loc = (x+(.132*s-x)*tucked, y+(.163-y)*tucked-.05*reach,
               (.011+rise)*tucked+.008*reach)
        self.key(f,at=loc,rot=(.69*tucked-.116*reach,0,yaw*(1-tucked)+.168*s*tucked))


def anchor(scroll):
    """Align the perch axis exactly with the parchment inside the moving bag."""
    x,y,z = scroll.location
    return x+STATION*cos(YAW),y+STATION*sin(YAW),z+PARCHMENT_RADIUS
