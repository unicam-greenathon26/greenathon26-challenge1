"""An acting pass for Pip on location, with separate leg, head and wing timing."""
from math import cos, sin, tau

import bpy

from companion import anatomy, shoulder
from expressions import gesture, smooth
from films import FPS, SHOT_FRAMES
from model import linear
from perching import Foot
from plumage import iris, speckles
from reader import eyelid, lid


def perform(carrier, launch, touchdown):
    bird,head,eyes,wings,tail = anatomy(carrier,separate_eyes=True,fixed_toes=False)
    speckles(bird,head)
    for i,eye in enumerate(eyes):
        iris(eye,2*i-1)
    feet = [Foot(carrier,side,launch) for side in (-1,1)]
    lashes = [lid(head) for _ in eyes]
    perched = launch>1
    blinks = (16,63,121) if perched else (37,86,120) if touchdown else (46,127)
    scene = bpy.context.scene
    for f in range(SHOT_FRAMES+2):
        scene.frame_set(f)
        t = (f-launch)*tau/(FPS*4)
        # Match the downstrokes and short glides in flight_score.wings.
        stroke = 12*t+.46*sin(2*t)
        effort = 1-(.5+.5*cos(2*t-1.621))**6
        air = smooth((f-launch)/12) if perched else 1
        opened = smooth((f-launch+9)/12) if perched else 1
        tucked = smooth((f-launch)/9) if perched else 1
        brace = catch = reach = settle = 0
        if touchdown:
            dt = f-touchdown
            brace = gesture(dt,-23,6,9)
            catch = gesture(dt,-3,8,4)
            reach = gesture(dt,-14,0,6)
            settle = smooth((dt-6)/13)
            air = smooth((-dt-1)/16)
            opened = 1-smooth((dt-2)/11)
            tucked = smooth((-dt-6)/10)
            effort *= 1-.95*brace
        lift = .06*sin(t*3)-.067*effort*cos(stroke-.84)
        pitch = air*(.792+.053*cos(2*t)+.042*effort*cos(stroke+.72))-.094*brace
        roll = air*.106*sin(t)
        rest = .061+.009*cos(t*3)
        if perched:
            rest += -.043*gesture(f,launch-11,launch,5)+.043*gesture(f,launch-2,launch+7,3)
        rest += .037*brace-.043*catch
        rise = (1-air)*rest+air*(.148+lift)
        bird.key(f,at=(0,0,rise),rot=(pitch,roll,.065*cos(3*t)*air))

        # Fixate before turning. Counter-rotate some of the bank as the
        # body tilts into each corner so the facial disk remains readable.
        bank = carrier.obj.rotation_euler.y
        pan = .263*cos(t*2)
        nod = .063
        tilt = -.91*roll-.68*bank
        if perched:
            look = gesture(f,14,34,8)
            anticipate = gesture(f,30,51,9)
            pan = (1-air)*(.153-.54*look+.216*anticipate)+air*pan
            nod -= (1-air)*(.161-.185*look+.166*anticipate)
            tilt += (1-air)*(.071*cos(t*2)-.154*look)
        if touchdown:
            pan = air*pan+(1-air)*(-.123+.301*settle)
            nod += .102*brace+.176*catch-.221*settle
            tilt += -.217*settle
        head.key(f,at=(0,-.011,.86-.039*catch),
                 rot=(-pitch+nod,tilt,pan))
        closed = 1-min(smooth(abs(f-b)/(2.1 if f<=b else 3.2)) for b in blinks)
        for i,eye in enumerate(eyes):
            eyelid(eye,lashes[i],f,2*i-1,closed)

        for foot in feet:
            foot.settle(f,tucked,rise,reach)
        tail.key(f,rot=(.045*cos(4*t)+opened*(-.552+.184*sin(2*t)+.115*effort*cos(stroke-1.16))
                        -.246*brace,.14*sin(t)*opened,.241*cos(t*2)*(1-opened)))
        for s,arm,wrist in wings:
            lift = (1-opened)*(.041+.05*sin(3*t))
            lift += opened*(.954+.702*effort*cos(stroke)+.234*brace-.271*catch)
            sweep = s*(.184+opened*(.013+.111*sin(stroke-.5))-.31*brace)
            # Reach past the guide's hat before the first downstroke.
            # Fold the primaries before the shoulder drops onto the book.
            fan = 1-smooth((f-touchdown-.5)/7.6) if touchdown else opened
            if perched:
                fan = smooth((f-launch+4)/6)
                lift += .41*gesture(f,launch-11,launch,4)
                sweep -= s*(.597 if s<0 else .19)*gesture(f,launch-9,launch+7,5)
            shoulder(arm,f,pitch-.118,sweep,-s*lift)
            fold = 1.828 if touchdown else 1.549
            wrist.key(f,rot=(fold+.061*cos(3*t)-fan*(fold-.16-.46*effort*sin(stroke-.61)),
                             s*(.415-fan*(.473+.41*effort*cos(stroke-.88))),
                             s*(.635+fan*(-.635+.104*cos(stroke)))))
    linear(feet)
