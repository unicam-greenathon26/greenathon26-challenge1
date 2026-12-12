"""One shared cue for Pip's little flight and the guide who follows it."""
from math import cos, sin, tau

from companion import anatomy, shoulder
from expressions import gesture, smooth
from model import frames


def flight(n):
    phase = (n-34)*tau/9
    lift = max(0,-cos(tau*n/144))**1.58
    height = .93*lift - .034*lift*cos(phase-.73)
    return phase, lift, height


def meet(stage, at, size):
    bird,head,eyes,wings,tail = anatomy(stage,at,size)
    for f,t in frames(1):
        n = f-1
        phase,rise,height = flight(n)
        open_wing = gesture(n,27,118,12)
        # He looks across first. A little nod and a slower blink settle
        # the head independently of the seven moving feather groups.
        turn = gesture(n,16,92,12)
        nod = gesture(n,107,124,7)
        pitch = rise*(.13+.035*cos(phase+.71))
        roll = -.106*rise*sin(t*2)
        bird.key(f,at=(at[0]+.33*rise,at[1]-.175*rise,at[2]+height),
                 rot=(pitch,roll,-.147-.32*rise))
        head.key(f,rot=(-pitch-.164-.224*turn+.235*rise+.286*nod,
                        -.85*roll+.137*cos(3*t)+.104*turn,
                        -.631*turn+.071*sin(t*3)+.196*gesture(n,102,135)))
        tail.key(f,rot=(.054*cos(t*4)-open_wing*(.354-.181*sin(phase)),
                        .112*rise*sin(3*t),.148*sin(t*2)))
        for s,arm,wrist in wings:
            lift = .062+.071*sin(2*t)+open_wing*(.786+.579*cos(phase))
            shoulder(arm,f,pitch-.109,s*(.184+.133*open_wing*sin(phase-.49)),-s*lift)
            wrist.key(f,rot=(1.87+.081*cos(3*t)-open_wing*(1.71-.48*sin(phase-.68)),
                             s*(.415-open_wing*(.466+.351*cos(phase-.862))),
                             s*(-.27+open_wing*(.27+.11*sin(phase)))))
        blink = min(smooth(abs(n-b)/(2 if n<=b else 3.5)) for b in (18,93,115))
        eyes.key(f,scale=(1,1,.053+.947*blink))
