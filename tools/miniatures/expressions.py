"""Acting beats for the six-second tabletop close-ups.

The turns are in film frames from zero. Gaze moves first, the face follows
and the eyes settle. The head's walking or playing motion remains additive.
"""
from math import cos, sin, tau

from model import frames, Part

# Start and end of the thought, horizontal turn, nod and sideways tilt.
# Positive Z looks screen right. Positive X looks down.
LOOKS = {
    'welcome': [(27,107,1.023,.664,-.096), (115,141,.27,.12,.071)],
    'ember-red': [(12,35,.122,.365,-.094), (53,121,.397,.08,.102)],
    'ember-blue': [(7,46,-.278,.147,-.046), (69,101,-.473,.014,-.122), (108,136,.117,.263,.071)],
    'court-left': [(28,91,.545,.029,.083), (99,137,-.163,.09,-.082)],
    'court-right': [(21,81,-.574,.086,-.072), (94,134,.263,.117,.082)],
    'march-blue': [(5,53,.42,.045,.089), (83,110,-.16,.214,-.075)],
    'march-green': [(18,57,-.263,.29,.102), (60,121,-.407,.025,-.04)],
    'lane-left': [(16,58,.273,-.039,-.054), (82,127,.466,.033,.053)],
    'lane-centre': [(36,67,-.395,.031,.069), (71,113,.418,-.064,-.074)],
    'lane-right': [(39,64,.079,.164,.035), (77,122,-.367,.018,.062)],
    # The green runner notices Pip first. The other two glance up
    # as he moves to the centre, then look back towards the finish.
    'street-left': [(5,28,.32,.077,.068), (74,104,.422,-.386,.079), (118,151,.216,-.193,-.094)],
    'street-centre': [(36,65,-.387,.04,-.031), (83,104,.132,-.357,-.12), (119,143,-.283,.021,.051)],
    'street-right': [(26,44,-.16,.037,.089), (56,83,.368,-.454,.088), (100,138,-.491,-.25,-.065)],
    'winner': [(11,46,-.452,.092,-.069), (57,93,.332,-.146,.09), (99,138,.119,.1,-.068)],
}

BLINKS = {
    'welcome': (28,109),
    'ember-red': (36,119),
    'ember-blue': (17,76,133),
    'court-left': (42,94),
    'court-right': (17,80,127),
    'march-blue': (11,75,137),
    'march-green': (32,115),
    'lane-left': (35,114),
    'lane-centre': (21,70,129),
    'lane-right': (53,102),
    'winner': (9,57,105),
    'street-left': (21,72,115),
    'street-centre': (46,82,132),
    'street-right': (14,52,98),
}


def smooth(x):
    v = min(1,max(0,x))
    return v*v*(3-2*v)


def gesture(frame, start, end, fall=9):
    return smooth((frame-start)/fall)*smooth((end-frame)/fall)


def action(role, n):
    lift = surprise = turn = pitch = tilt = glance = 0
    for start, end, yaw, nod, lean in LOOKS[role]:
        body = gesture(n,start+2,end+3)
        eyes = gesture(n,start,end,3)
        turn += body*yaw
        pitch += body*nod
        tilt += body*lean
        glance += yaw*(.107*eyes-.068*body)
        lift += body
        surprise += gesture(n,start-2,start+18,7)
    if role == 'welcome':
        from greeting import flight
        t = tau*n/144
        tracking = gesture(n,29,110)
        _,rise,height = flight(n)
        # Keep a three-quarter view as the lens swings around the two
        # faces. Counter the little wave of the head as Pip climbs.
        pitch -= tracking*(.403*height+.066*cos(4*t))
        turn += tracking*(.09*rise-.105*sin(t)-.097*sin(2*t))
    if role == 'winner':
        lift = .5+.5*cos(tau*n/48)
        surprise = lift**4
    blink = min(smooth(abs(n-b)/(2 if n<=b else 3.2)) for b in BLINKS[role])
    return (pitch,tilt,turn),glance,lift,surprise,blink


def pose(role, neck, eyes, brows, smile):
    for frame,t in frames(1):
        turn, glance, lift, surprise, open_eye = action(role,frame-1)
        neck.key(frame,rot=turn)
        size = (.067+.933*open_eye)*(1+.11*surprise-.06*lift)
        eyes.key(frame,at=(.509*sin(glance),-.509*cos(glance),-.064-.008*turn[0]),
                 rot=(0,0,glance),scale=(1,1,size))
        raise_brow = .009*lift+.026*surprise-.013*(1-open_eye)+.004*sin(3*t)
        brows.key(frame,at=(0,-.51+.238*raise_brow,.118+raise_brow),
                  rot=(0,-.034*turn[2]-.016*surprise,0))
        mood = .62*lift+.28*(.5+.5*cos(t*3))+.1*surprise
        smile.key(frame,scale=(.912+.192*mood,.78+.31*mood,.661+.459*mood))


def pivots(head):
    neck = Part('Attention', at=head.obj.location.copy())
    neck.obj.parent = head.obj.parent
    head.obj.parent = neck.obj
    head.obj.location = (0,0,0)
    return neck,Part('Brows',head,(0,-.51,.118)),Part('Grin',head,(0,-.484,-.341))
