"""Pip reads from left to right, then spots the reader beyond the desk."""
from math import cos, sin, tau, sqrt

from actors import INK
from companion import anatomy, shoulder
from expressions import gesture, smooth
from model import frames, Part


def lid(head):
    # The dark lash follows the round facial disk all the way to the tips.
    arc = Part('Wink',head)
    points,radii = [],[]
    for k in range(-10,11):
        u = k/10
        x,z = .147*u,.047-.072*u*u
        y = -.27-.175*sqrt(1-(x/.265)**2-(z/.306)**2)
        points.append((x,y+.445,z))
        radii.append(.007+.012*(1-u*u))
    arc.line(points,radii,INK)
    return arc


def eyelid(eye, lash, f, side, contraction):
    # Let the curved line come through the face before the last
    # catchlight disappears, including between exported poses.
    close = smooth((contraction-.732)/.113)
    arch = smooth((contraction-.404)/.283)
    eye.key(f,at=(0,-.37+.166*close,.009),scale=(1,1,1-.94*contraction))
    lash.key(f,at=(side*.212,-.407-.048*arch,.009),
                  scale=(1,1,.25+.75*arch))


def read(stage, surface):
    perch = surface+.0068
    bird,head,eyes,wings,tail = anatomy(stage,(0,0,perch),1.713,separate_eyes=True)
    lashes = [lid(head) for _ in eyes]
    for f,t in frames(1):
        n = f-1
        # Both sets of toes stay put until the upstroke. Fold the long
        # primaries away again after the feet return to the book.
        phase = (n-58)*tau/9
        flap = gesture(n,51,117,11)
        rise = gesture(n,60,111,20)
        lift = rise*(.527-.041*cos(phase-.82))
        pitch = rise*(.097+.031*cos(phase+.34))
        bank = -.08*rise*sin(2*t)
        bird.key(f,at=(.123*rise*cos(2*t),-.174*rise,perch+lift),
                 rot=(pitch,bank,.113*rise*cos(2*t)))
        tail.key(f,rot=(.044*cos(t*4)-flap*(.24-.166*sin(phase)),
                        .138*rise*sin(3*t),.112*sin(t*2)))

        # His eyes follow each page to the left, then catch the final
        # illustration on the right before the camera comes up to meet him.
        reading = gesture(n,2,70,10)
        right = .352*reading-.724*gesture(n,13,35,9)-.657*gesture(n,44,59,7)
        hello = gesture(n,112,142,10)
        dip = .026*gesture(n,50,66,8)+.052*gesture(n,103,116,7)
        head.key(f,at=(0,-.011-.056*reading,.86-dip+.01*sin(4*t)),
                 rot=(-.152-pitch+.638*reading+.114*rise+.226*gesture(n,104,121,8),
                      -.9*bank+.087*cos(3*t)-.223*hello,
                      -.135+right+.302*gesture(n,62,90,13)+.061*sin(3*t)))
        for i,eye in enumerate(eyes):
            blink = min(smooth(abs(n-b)/(2 if n<=b else 3.2)) for b in (25,62,108))
            wink = gesture(n,120,133,4) if i else 0
            contraction = 1-blink*(1-wink)
            eyelid(eye,lashes[i],f,2*i-1,contraction)

        for s,arm,wrist in wings:
            wave = gesture(n,111,143,10) if s>0 else 0
            effort = flap*(.73+.503*cos(phase))
            lift = .063+.064*sin(2*t)+effort+wave*(1.106+.261*sin(12*t))
            sweep = -.15+.089*flap*sin(phase-.52)-.21*wave
            shoulder(arm,f,pitch-.134,s*sweep,-s*lift)
            wrist.key(f,rot=(1.37+.074*cos(3*t)-flap*(1.181-.42*sin(phase-.68))-.33*wave,
                             s*(.551-flap*(.527+.307*cos(phase-.862))),
                             s*(-.093+flap*(.093+.11*sin(phase)))))
