"""Three costumed runners and spectators for the flight past Santa Maria."""
from math import pi, tau
from random import Random

from actors import RED, GREEN, BLUE, IVORY, GOLD, Player
from festa import guest, PAIRS
from model import Part, frames
from performance import stride

LINE = -18.04


def course():
    track = Part('Traguardo')
    track.box((0,-17.214,.007),(6.37,27.398,.028),'BC392F',.006)
    for s in (-1,1):
        for x,w in [(2.857,.043),(3.031,.153),(3.136,.01)]:
            track.box((s*x,-17.214,.019),(w,27.398,.017),GOLD,.003)
        for k in range(75):
            y = -3.706-.3639*k
            track.box((s*2.694,y,.024),(.079,.079,.011),IVORY,.002,(0,0,pi/4),seg=1)
    for dy,w,c in [(-.351,.063,GOLD),(0,.386,IVORY),(.351,.063,GOLD)]:
        track.box((0,LINE+dy,.024),(5.76,w,.014),c,.002,seg=1)
    for j in range(7):
        x = (j-3)*.775
        track.box((x,LINE,.031),(.178,.178,.009),'AB4429',.002,(0,0,pi/4),seg=1)
    for s,cloth,look,lead in [(-1,BLUE,0,.027),(0,RED,1,.41),(1,GREEN,2,-.32)]:
        size = .64
        at = (1.66*s,-4.315-lead,.021)
        athlete = Player(None,at,size,cloth,look)
        cycles = 11
        stride(athlete,cycles=cycles,phase=.738+1.92*s)
        # Match the translation to the ankle motion in the planted interval.
        distance = .82*cycles*size/.326
        for f,t in frames(1):
            athlete.body.key(f,at=(at[0],at[1]-distance*t/tau,at[2]))


def audience():
    rng = Random(1584)
    for side in (-1,1):
        for i in range(15):
            style = 'court' if i in (0,6,9,13) else 'drums' if i%4==0 else 'wave'
            cloth,trim = PAIRS[((i//2)+side)%3]
            if style=='court':
                cloth,trim = rng.choice(['933845','2E507D','933C63']),GOLD
            x = side*rng.uniform(4.127,4.751)
            person = guest('Applause',x,cloth,trim,(i+side)%4,style)
            person.obj.location.y = -4.74-i*1.407
            person.obj.rotation_euler.z = -side*rng.uniform(1.122,1.743)
            person.obj.scale = (rng.uniform(.886,1.115),)*3
