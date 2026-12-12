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


def flourish(site,n,t,side):
    if site=='palazzo':
        return gesture(n,154,183,12) if side==1 else 0
    if site=='rocca':
        # Recoil from two splashes.
        return .39*(gesture(n,42,61,8)+gesture(n,117,139,8))
    if site=='santamaria':
        # Answer the two swifts on opposite wings.
        return .64*gesture(n,76,108,14) if side==-1 else .74*gesture(n,129,161,13)
    return (.625+.15*sin(9*t))*gesture(n,89,118,10) if side==1 else 0


def feathers(rig,site,f,t,phase,spread,pitch):
    _,_,_,wings,tail = rig
    tail.key(f,rot=(.044*cos(t*4)-spread*(.306-.15*sin(phase-.85)),
                    .118*spread*sin(3*t),.148*sin(t*2)))
    for s,arm,wrist in wings:
        wave = flourish(site,f-1,t,s)
        lift = .078+.04*sin(3*t)+wave*(.978+.136*sin(14*t))
        lift += spread*(.846+.553*cos(phase))
        sweep = .185+spread*(.172+.111*sin(phase-.5))-.115*wave
        shoulder(arm,f,pitch-.118,s*sweep,-s*lift)
        wrist.key(f,rot=(1.828+.051*cos(3*t)-spread*(1.59-.428*sin(phase-.61))-.665*wave,
                         s*(.415-spread*(.473+.368*cos(phase-.84))-.194*wave),
                         s*(.635+spread*(-.635+.104*cos(phase))-.447*wave)))


def watch(book,site,scale):
    yaw,blinks,winking = CUES[site]
    shelf = max(v.z for v in book.points)
    size = scale/book.obj.scale.x
    home = Vector((0,0,shelf))
    facing = (0,0,yaw-book.obj.rotation_euler.z)
    pivot = Part('Perch',book,home,facing,size)
    rig = anatomy(pivot,separate_eyes=True,fixed_toes=False)
    bird,head,eyes,_,_ = rig
    head.obj.rotation_mode = 'YXZ'
    for _,arm,_ in rig[3]:
        arm.obj.location.y += .064
        arm.obj.location.z -= .028
    speckles(bird,head,tabletop=True)
    for i,eye in enumerate(eyes):
        iris(eye,2*i-1)
    feet = [Foot(pivot,side,0) for side in (-1,1)]
    lashes = [lid(head) for _ in eyes]
    scene = bpy.context.scene
    for f,t in frames(1):
        scene.frame_set(f)
        n = f-1
        phase = (n-47)*tau/8
        flight = site=='palazzo'
        air = gesture(n,52,134,21) if flight else 0
        spread = gesture(n,43,143,12) if flight else 0
        tucked = gesture(n,53,128,9) if flight else 0
        reach = gesture(n,119,134,6) if flight else 0
        bounce = gesture(n,41,52,5)+gesture(n,130,142,5) if flight else 0
        turn = -.176*air+.048*air*cos(t*4)
        angles = (.163*air-.06*reach,.127*sin(2*t)*air,turn)
        shift = Vector((-.387+.089*cos(t*3),-.284,1.027-.062*cos(phase-.86)))
        at = home+shift*air*size
        if flight:
            pivot.key(f,at=at)
        rise = .064+.009*cos(t*3)+air*.073-.042*bounce
        body = Vector((0,0,rise))
        bird.key(f,at=body,rot=angles)
        for foot in feet:
            foot.settle(f,tucked,rise,reach)
        feathers(rig,site,f,t,phase,spread,angles[0])

        attention,focus = glance(site,n)
        transform = Matrix.LocRotScale(at,Euler(facing),Vector((size,)*3))
        target = (book.obj.matrix_world@transform).inverted()@focus
        roll = .09*cos(2*t)-.139*gesture(n,24,52,9)-angles[1]*.83
        if site=='rocca':
            roll += .173*gesture(n,105,143,15)
        # Extend the neck beyond the leading edge before turning to the
        # side. This leaves space for both the cheeks and the opening wing.
        crane = attention*(.107 if site!='palazzo' else .081)
        neck = Vector((0,-.011-1.11*crane,.86-.024*bounce+crane))
        head.key(f,at=neck,rot=direction(target,attention,body,angles,neck,roll,t))
        blink = min(smooth(abs(n-b)/(2.1 if n<=b else 3.2)) for b in blinks)
        for i,eye in enumerate(eyes):
            side = 2*i-1
            wink = gesture(n,172,184,4) if side==winking else 0
            eyelid(eye,lashes[i],f,side,1-blink*(1-wink))
    linear([pivot,*feet])


def perch(base,site,scale,ground,volumes):
    from scenery import volume
    # Stack from the actual cover bounds. The rolled edge of the binding
    # extends a little below the nominal origin.
    for x,y,yaw,colour,size in volumes:
        book = volume(base,(x,y,0),yaw,colour,size)
        book.obj.location.z = ground+.00038-size*min(v.z for v in book.points)
        ground = book.obj.location.z+size*max(v.z for v in book.points)
    watch(book,site,scale)
