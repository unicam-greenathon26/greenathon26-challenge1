"""Drumstick fulcrums and a downstroke, rebound and recovery on every beat."""
from bisect import bisect_right
from math import cos, pi, sin, tau

from mathutils import Euler, Vector

from actors import BROWN, GOLD, SUN
from model import frames, linear, Part

SHOULDER = -.486
SPREAD = .276
ELBOW = -1.482
GRIP = Vector((0,-.021,-.408))
HEAD = .223
RADIUS = .046


def stick(arm, cuff, side):
    # Solve the endpoint in the drum's coordinates, then express the shaft
    # relative to the grip. Tilting the whole torso carries the drum as well.
    shoulder = Euler((SHOULDER,-side*SPREAD,0)).to_matrix()
    elbow = Euler((ELBOW,0,0)).to_matrix()
    strike = Vector((.106*side,-.679,HEAD+RADIUS))
    local = shoulder.transposed() @ (strike-arm.obj.location)
    tip = elbow.transposed() @ (local-cuff.obj.location)-GRIP
    handle = Part('Drumstick',cuff,GRIP)
    handle.stick(-.49*tip,tip,.023,BROWN,12)
    for k in (-.441, .706):
        handle.stick(k*tip,(k+.054)*tip,.026,GOLD,12)
    handle.oval(tip,RADIUS,SUN,n=16)
    return handle


def stroke(u, wrist):
    # The stick springs back before the arm follows. Leave a small trough
    # before the next preparatory lift, and accelerate into the brief contact.
    rebound, level, high = (.127,.64,.853) if wrist else (.199,.37,.747)
    if u < rebound:
        return level*sin(.5*pi*u/rebound)
    if u < .38:
        return .186+(level-.186)*cos(.5*pi*(u-rebound)/(.38-rebound))**2
    if u < high:
        return .186+.814*sin(.5*pi*(u-.38)/(high-.38))**2
    return cos(.5*pi*(u-high)/(1-high))


def between_hits(frame, hand):
    """Alternate hands on the actual accents, including uneven eighth notes."""
    tick = frame-1
    j = bisect_right(hand,tick)
    if j==0:
        # Wait in a relaxed pose before lifting for the first strike.
        return max(.38,1-(hand[0]-tick)/22)
    if j==len(hand):
        return min(.38,(tick-hand[-1])/17)
    return (tick-hand[j-1])/(hand[j]-hand[j-1])


def rhythm(player, phase, beats=()):
    for side,(a,b) in zip((-1,1),player.arms):
        handle = stick(a,b,side)
        hand = beats[int(side>0)::2]
        for f,t in frames(1):
            u = between_hits(f,hand) if hand else ((t*6+phase)/tau + (.5 if side>0 else 0))%1
            if u > .99999:
                u = 0
            strength = .914+.086*cos(t*2+phase)
            lift = stroke(u,False)*strength
            roll = stroke(u,True)*strength
            a.key(f,rot=(SHOULDER-.144*lift,-side*SPREAD,0))
            b.key(f,rot=(ELBOW-.363*lift,0,0))
            handle.key(f,rot=(0,0,side*.8*roll))
        linear([a,b,handle])
