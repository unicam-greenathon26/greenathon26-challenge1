"""Blender accessory and independent character clips for the festival walk."""
from math import cos, sin, pi
from pathlib import Path
import sys

import bpy
from mathutils import Vector, Quaternion

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from actors import GOLD, IVORY, LEATHER, CHESTNUT, owl_model
from model import Part, X, Y, finish, frames, reset
from perching import BIRD_SCALE, PARCHMENT_RADIUS, YAW
from studio import studio, stash, export_tracks

TAN = 'C4723A'
WAX = 'AD2D24'
PARCHMENT = 'FFDE95'


def satchel():
    """A stitched pack, a rolled map and Pip's rail in the guide's torso space."""
    bag = Part('Satchel')
    bag.box((0,.363,.27),(.696,.286,.606),LEATHER,.093,seg=4)
    bag.box((0,.403,.273),(.67,.293,.554),TAN,.069,seg=4)
    bag.box((0,.44,.407),(.718,.29,.298),'8A4020',.056,seg=3)
    bag.box((0,.551,.257),(.135,.082,.326),CHESTNUT,.031)
    bag.box((0,.589,.258),(.167,.055,.157),GOLD,.02)
    bag.box((0,.622,.258),(.108,.025,.089),LEATHER,.007)
    bag.cylinder((0,.641,.257),.019,.02,GOLD,.004,X,n=10)
    for side in (-1,1):
        bag.box((side*.257,.55,.189),(.067,.038,.251),LEATHER,.013)
        for k in range(4):
            bag.stick((side*(.107+.059*k),.588,.305),
                      (side*(.135+.059*k),.588,.305),.0072,'F8C571',6)
        for h in (.104,.385):
            bag.cylinder((side*.26,.591,h),.025,.024,GOLD,.005,X,n=10)
        bag.line([(side*.203,.398,.504),(side*.249,.256,.601),
                  (side*.226,.048,.686),(side*.232,-.114,.667),
                  (side*.286,-.178,.548),(side*.31,-.081,.411),
                  (side*.304,.177,.344),(side*.236,.332,.291)],.037,LEATHER)
    # Parchment with exposed spiral ends and two burnished leather ties.
    scroll = Part('Parchment',bag,(-.177,.607,.584),(0,0,YAW))
    scroll.cylinder((0,0,0),PARCHMENT_RADIUS,1.52,PARCHMENT,.012,Y,22)
    for side in (-1,1):
        scroll.cylinder((side*.76,0,0),.093,.01,TAN,.002,Y,20)
        scroll.cylinder((side*.767,0,0),.071,.009,IVORY,.002,Y,20)
        scroll.cylinder((side*.773,0,0),.038,.009,LEATHER,.002,Y,18)
        tie = .188+side*.237
        scroll.cylinder((tie,0,0),.111,.083,LEATHER,.009,Y,22)
        scroll.cylinder((tie,0,0),.112,.022,GOLD,.004,Y,22)
        bag.line([(side*.237,.565,.407),(side*.237,.568,.502),
                  (side*.237,.516,.582),(side*.233,.392,.523)],.031,LEATHER)
    scroll.oval((.554,.094,.013),(.068,.025,.074),WAX,n=12)
    scroll.oval((.554,.114,.013),(.039,.01,.038),'EE613A',n=10)
    perch = Part('Perch',bag,(-.686,.738,.677),(0,0,pi),BIRD_SCALE)
    return bag,perch


def anatomy(perch, at=(0,0,0), scale=1, separate_eyes=False, fixed_toes=True):
    bird,head,eyes,arms = owl_model(perch,at,scale,separate_eyes,fixed_toes)
    wings = []
    for side,arm in zip((-1,1),arms):
        # The outer primaries fold behind the short coverts on the rail.
        wrist = Part('Primary feathers',arm,(side*.259,.063,-.279))
        for i in range(6):
            # Layer the ends within one feather outline, leaving a fine
            # tawny crescent as the primaries fan through a downstroke.
            angle = .584-.048*i
            reach = .365-.023*i
            pos = (side*(.157-.018*i),-.155+.068*i,-.229+.018*i)
            rot = (.145*(i-2),-side*angle,0)
            wrist.oval(pos,(.097,.064,reach),('7D422D','6E352A','945037')[i%3],rot,n=12)
            tip = (pos[0]+side*.023,pos[1],pos[2]-.034)
            wrist.oval(tip,(.078,.053,reach-.014),'DA8A46',rot,n=10)
        for i in range(3):
            arm.oval((side*(.175+.077*i),.063,-.282+.053*i),(.084,.082,.131),
                     ('B06039','A94C22','A45C2D')[i],(0,-side*.718,0),n=10)
        wings.append((side,arm,wrist))
    tail = Part('Tail fan',bird,(0,.27,.273))
    for i in range(-2,3):
        tail.oval((i*.067,.117,-.038),(.083,.216-.016*abs(i),.044),
                  ('8F4B2D','63352A')[i%2],(-.19,0,-.183*i),n=10)
    # A row of lighter markings reads clearly from the chase camera.
    for i in range(-2,3):
        head.oval((.15*i,.405-.024*i*i,.077-.031*(i%2)),(.038,.024,.054),
                  'E19449',(-.216,0,-.265*i),n=9)
    return bird,head,eyes,wings,tail


def shoulder(arm, frame, pitch, sweep, lift):
    # Lift in the horizontal flight frame, not around the tilted body.
    arm.obj.rotation_mode = 'QUATERNION'
    arm.obj.rotation_quaternion = (Quaternion((1,0,0), -pitch) @
                                   Quaternion((0,0,1), sweep) @
                                   Quaternion((0,1,0), lift))
    arm.obj.keyframe_insert(data_path='rotation_quaternion', frame=frame)


def animate(rig, flying):
    bird,head,eyes,wings,tail = rig
    for f,t in frames(1):
        # Twelve beats in four seconds. Stretch into two short glides,
        # then lift the wrists a fraction of a beat after the shoulders.
        stroke = 12*t + .46*sin(2*t)
        effort = 1-(.5+.5*cos(2*t-1.621))**6
        if flying:
            pitch = .792+.053*cos(2*t)+.042*effort*cos(stroke+.72)
            roll = .106*sin(t)
            heave = .06*sin(t*3)-.067*effort*cos(stroke-.84)
            bird.key(f,at=(0,0,.148+heave),rot=(pitch,roll,.065*cos(3*t)))
            head.key(f,rot=(-pitch+.063,-roll*.91,.263*cos(t*2)))
            tail.key(f,rot=(-.552+.184*sin(2*t)+.115*effort*cos(stroke-1.16),.14*sin(t),0))
            for s,arm,wrist in wings:
                lift = .954+.702*effort*cos(stroke)
                shoulder(arm,f,pitch-.118,s*(.197+.111*sin(stroke-.5)),-s*lift)
                wrist.key(f,rot=(.16+.46*effort*sin(stroke-.61),
                                 -s*(.058+.41*effort*cos(stroke-.88)),s*.104*cos(stroke)))
        else:
            bird.key(f,at=(0,0,0),rot=(.033*cos(t*3),.043*cos(t*2),.091*sin(t)))
            head.key(f,rot=(-.196+.091*sin(t*3),.167*sin(2*t),.33*cos(2*t)+.214*sin(t)))
            tail.key(f,rot=(.063*cos(4*t),.08*sin(t*3),.241*cos(t*2)))
            for s,arm,wrist in wings:
                shoulder(arm,f,-.178,0,-s*(.026+.078*sin(t*3)))
                wrist.key(f,rot=(1.88+.073*cos(3*t),s*0.42,-s*.268))
        blink = max(0,cos(t*2+1.23))**54
        eyes.key(f,scale=(1,1,1-.94*blink))


def clips():
    bag,perch = satchel()
    rig = anatomy(perch)
    animate(rig,False)
    stash('idle')
    animate(rig,True)
    stash('flight')
    return bag,perch


def performance(folder):
    """Frame the full takeoff and landing on the guide for the editable file."""
    from actors import Player
    from model import parts
    from walker import breathe

    scene = reset(4)
    bag,perch = clips()
    scene.frame_end = 193
    for part in parts:
        data = part.obj.animation_data
        if data:
            data.nla_tracks['idle'].strips[0].repeat = 2
            flight = data.nla_tracks['flight']
            flight.mute = False
            strip = flight.strips[0]
            strip.frame_start = 42
            strip.frame_end = 138
            strip.blend_in = 12
            strip.blend_out = 16
    guide = Player(None,(0,0,0),.58)
    breathe(guide)
    bag.obj.parent = guide.top.obj
    home = tuple(perch.obj.location)
    # The body turns only after clearing the cap and levels before landing.
    for f,at,bank,yaw in [
        (1,home,0,0),(41,home,0,0),
        (48,(-1.026,.965,1.39),.142,.092),
        (58,(-1.619,.787,2.094),-.103,.431),
        (77,(-1.857,.097,1.969),-.21,1.403),
        (92,(-1.381,-.528,2.11),-.206,2.69),
        (108,(-1.838,.161,2.284),.124,4.264),
        (119,(-1.624,.862,1.724),.168,5.732),
        (132,(-.945,.941,1.242),-.113,6.067),
        (138,home,0,2*pi),(193,home,0,2*pi),
    ]:
        perch.key(f,at=at,rot=(0,bank,pi+yaw))
    finish(0)
    scene.frame_set(1)
    studio(scene,focus=1.21,width=3.13)
    camera = scene.camera
    camera.location = (-1.96,6.28,2.5)
    camera.rotation_euler = (Vector((-.38,.14,1.175))-camera.location).to_track_quat('-Z','Y').to_euler()
    folder.mkdir(exist_ok=True,parents=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene.render.filepath = str(folder/'pip-')
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/'pip.blend'),compress=True)


if __name__ == '__main__':
    reset(4)
    clips()
    finish(10)
    export_tracks(HERE.parents[1]/'frontend/public/game/assets/stage/pip.glb')
    performance(HERE/'renders')
