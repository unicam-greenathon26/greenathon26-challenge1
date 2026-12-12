"""Running on the moving street. All lengths are in the actor's rest space."""
from math import acos, atan2, cos, hypot, pi, sin, sqrt, tau

from mathutils import Matrix

from films import FPS, SHOT_FRAMES
from model import linear
from performance import roll_sole
from track import ROAD, SPEED, samples

# Five frames in contact, eleven in the air. The offsets spread all three
# landings across whole film frames for the effects track and stage sounds.
CYCLE = 16
STANCE = 5
START = -.353


def position(t, lane):
    return -.731-.254*cos(t+lane*2.1)


def foot_path(boot, t, lane, size, age):
    """Plant in road coordinates, then swing to the next heel strike."""
    t0 = t - tau*age/SHOT_FRAMES
    start = position(t0, lane)
    next_step = position(t0+tau*CYCLE/SHOT_FRAMES, lane)
    return stride_path(boot,age,SPEED/(FPS*size),(start-position(t,lane))/size,(next_step-start)/size)


def stride_path(boot, age, advance, offset=0, next_offset=0):
    """In local space the street moves back by advance per unit of gait time."""
    y = offset + START
    if age <= STANCE:
        y += advance*age
        release = 0
        pitch = .633*max(0, (age-2.85)/(STANCE-2.85))**1.55
        lift = 0
    else:
        release = (age-STANCE)/(CYCLE-STANCE)
        air = sin(pi*release)
        # Match the road's velocity at both ends of a cubic Hermite swing.
        travelled = advance*STANCE
        span = advance*(CYCLE-STANCE)
        a = release*release*(3-2*release)
        y += travelled*(1-a) + next_offset*a + span*(release-a)
        pitch = .633*(1-release) + .89*air*cos(pi*release)
        lift = .246*air*(1.344-release)
    z, roll = roll_sole(boot, pitch, release)
    return y-roll, z+lift+.00025, pitch


def solve(limb, target, hip, sway, frame):
    """Bend two equal 44 cm links. Counter-roll the boot to keep the sole flat."""
    thigh, shin, boot = limb
    y, z, pitch = target
    vertical = hypot(hip-z, sway)
    lean = atan2(sway, hip-z)
    knee = 2*acos(min(1,hypot(vertical, y)/.88))
    angle = atan2(y,vertical)-knee/2
    thigh.key(frame,rot=(angle,lean,0))
    shin.key(frame,rot=(knee,0,0))
    foot = (Matrix.Rotation(-angle-knee,3,'X') @ Matrix.Rotation(-lean,3,'Y')
            @ Matrix.Rotation(pitch,3,'X'))
    boot.key(frame,rot=foot.to_euler())


def running_pose(player, f, age, targets):
    """Solve both legs as a pair, with the opposite arm leading each step."""
    angle = tau*age/CYCLE
    load = cos(2*angle-tau*STANCE/CYCLE)
    sway = -.024*cos(angle-pi*STANCE/CYCLE)
    # Keep a little flex in the knee at full extension by bringing the
    # pelvis down to the reach of the more extended leg.
    reach = min(z+sqrt(.879**2-y*y-sway*sway) for y,z,_ in targets)
    hip = min(.907-.066*load,reach)
    player.root.key(f,at=(sway,0,hip))
    swing = cos(angle+.43)
    player.top.key(f,rot=(-.174+.037*load,.045*sin(angle),-.142*swing))
    player.head.key(f,rot=(-.026-.049*load,.038*swing,.175*swing))
    for j,(limb,(upper,lower)) in enumerate(zip(player.legs,player.arms)):
        solve(limb,targets[j],hip,sway,f)
        side = j*2-1
        arm = -side*swing
        upper.key(f,rot=(.635*arm+.365,-side*.383,.11*side))
        lower.key(f,rot=(-1.281+.162*arm,0,0))


def run(player, lane):
    size = player.body.obj.scale.x
    for f,t in samples():
        age = (f-1+5*lane)%CYCLE
        targets = [foot_path(boot,t,lane,size,(age+j*CYCLE/2)%CYCLE)
                   for j,(_,_,boot) in enumerate(player.legs)]
        player.body.key(f,at=(lane*1.692,position(t,lane),ROAD))
        running_pose(player,f,age,targets)
    linear([player.root, *(part for leg in player.legs for part in leg)])
