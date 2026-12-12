"""Pip invites the visitor to open the book, follows the fold and waves."""
from math import cos, exp, sin

from companion import anatomy, shoulder
from binding import GOLD, LIGHT
from model import Part, X, frames
from paper_fold import ease
from scenery import volume


def pulse(f, a, b, c, d):
    return ease((f-a)/(b-a))*(1-ease((f-c)/(d-c)))


def performer(desk):
    # The perch is a second, smaller book, just clear of the turning cover.
    stack = volume(desk,(.512,2.079,.0076),-.127,'A83121',1.31)
    tooling = Part('Spine foil',stack,finish='Gilding')
    # Inlaid bosses and gold-tooling on the second book.
    for j in range(-2,3):
        tooling.box((j*.049,-.414,.114),(.021,.004,.021),LIGHT if j%2 else GOLD,
                    .001,(0,.785,0))
    for side in (-1,1):
        for x in (.238,.482):
            tooling.cylinder((side*x,-.39,.113),.016,.005,GOLD,.001,X,12)
        for z in (.059,.171):
            tooling.stick((.193*side,-.389,z),(.306*side,-.389,z),.004,GOLD)
    perch = Part('Pip perch',stack,(0,0,.2366),(0,0,.146),.85)
    bird,head,eyes,wings,tail = anatomy(perch)
    for f,t in frames(1):
        breath = sin(t*3-.537)
        look = pulse(f,7,23,105,129)
        # Gaze follows the star, over the standing lid and down to the tower.
        tilt = -.286 + .523*look - .388*pulse(f,31,53,60,78)
        pan = .027 - .551*pulse(f,7,19,40,60) - .428*pulse(f,57,79,105,127)
        nod = pulse(f,93,99,100,107) + pulse(f,161,167,168,176)
        roll = -.14 + .293*look + .307*pulse(f,115,130,148,174)
        bird.key(f,rot=(0,0,0),scale=(1-.006*breath,1-.006*breath,1+.013*breath))
        head.key(f,rot=(tilt+.026*breath+.144*nod,roll+.049*cos(3*t),pan+.054*cos(2*t)))
        tail.key(f,rot=(.076*cos(4*t),.054*sin(t*3),.15*cos(t*2)))
        blink = max(exp(-((f-c)/1.67)**2) for c in (11,68,116,166))
        eyes.key(f,scale=(1,1,1-.962*blink))
        for side,arm,wrist in wings:
            if side < 0:
                reach = pulse(f,1,19,35,65)
                fan = pulse(f,3,22,34,61)
                beat = -.256*pulse(f,16,24,26,38)
            else:
                reach = pulse(f,111,131,153,174)
                fan = pulse(f,114,134,153,171)
                beat = .255*sin((f-126)*.429)*reach
            lift = .051+.041*cos(3*t)+reach*1.207+beat
            arm.key(f,at=(side*(.302+.061*reach),0,.549-.032*reach))
            shoulder(arm,f,-.178+.24*reach,-side*.192*reach,-side*lift)
            wrist.key(f,rot=(1.736-1.581*fan+.82*fan*(1-fan),side*(.61-.754*fan-.445*beat),
                             side*(.68-.817*fan)))
    return bird
