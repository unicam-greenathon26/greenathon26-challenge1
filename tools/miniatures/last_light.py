"""Fountain garden, lookout railing and Pip's book at the last stop."""
from math import cos, sin, tau, pi
from random import Random

from actors import GOLD, IVORY
from gardens import oak, hedge, pine, spire
from landmarks import keep, fontana
from model import Part, frames
from piazza import lantern, bench, bouquet
from scenery import volume
from village import Street, paving

BOOK = (5.413,-14.108,1.142)
COVER = BOOK[2]+.234*1.127


def parapet():
    base = Part('Belvedere',at=(BOOK[0],BOOK[1],0))
    base.box((0,0,.108),(6.34,.944,.22),'C58B67',.042)
    for i in range(-4,5):
        x = i*.671
        base.turn((x,0,0),[(.186,.269),(.305,.264),(.317,.197),(.413,.151),
                  (.554,.103),(.75,.227),(.819,.21),(.887,.152),(.971,.211)],'F1CB9A',20)
    base.box((0,0,.915),(6.206,.771,.109),'CF976D',.027)
    base.box((0,0,1.041),(6.34,1.022,.202),'F6D6AD',.037)
    book = volume(base,(0,0,BOOK[2]),-.134,'2D708D',1.127)
    for side in (-1,1):
        book.box((side*.464,0,.234),(.013,.597,.007),GOLD,.002)
        book.box((0,side*.294,.234),(.928,.013,.007),GOLD,.002)
        for j in (-1,1):
            book.box((side*.44,j*.271,.234),(.057,.057,.008),GOLD,.002,(0,0,.785))
    book.box((.261,-.289,.233),(.136,.323,.012),'B94332',.002)
    book.box((.261,-.448,.121),(.136,.219,.009),'B33B31',.002,(pi/2,0,0))
    book.box((.261,-.453,.047),(.136,.01,.024),GOLD,.002)
    for i in range(2):
        bouquet(Part('Nasturtiums',base,(-1.07-1.11*i,.04,BOOK[2]),(0,0,2.4*i),.513+.288*i))


def lights():
    rng = Random(238)
    for i in range(73):
        point = Part('Firefly',finish='Light')
        point.oval((0,0,0),rng.uniform(.013,.031),rng.choice((IVORY,'FFE057')),n=7)
        x,y,z = rng.uniform(-12,10),rng.uniform(-13.25,.875),rng.uniform(.81,5.23)
        phase = rng.uniform(0,tau)
        for f,t in frames(4):
            glow = .52+.5*cos(t*3+phase)
            point.key(f,at=(x+.454*sin(t+phase),y+.651*cos(t+phase),
                      z+.321*cos(2*t+phase)),scale=max(.046,glow))


def garden():
    st = Street(723)
    paving((0,-6),(50,59))
    keep(Part('Rocca',at=(0,8,0),scale=4.875))
    fontana(Part('Fonte',at=(.232,-2.974,-.247),scale=3.27))
    for side in (-1,1):
        for i in range(5):
            x = side*st.rng.uniform(14,17)
            y = -24+6.11*i
            st.instance(oak if i%2 else pine,(x,y,0),side*i,st.rng.uniform(1.13,1.814))
            st.instance(spire,(x-side*2.415,y-2.712,0),i,st.rng.uniform(.78,1.33))
        for i in range(13):
            st.instance(hedge,(side*(10.65+.174*cos(i)),2-i*1.762,0),1.5,.882)
        for i in range(4):
            for j in range(4):
                st.instance(hedge,(side*(5.643+i*2.82),2.139-j*.636,0),.617*j,.771)
        for i in range(3):
            y = -2.874-6.403*i
            st.instance(bench,(side*8.367,y,0),-side*pi/2)
            st.instance(bouquet,(side*8.524,y+1.654,0))
            st.instance(lantern,(side*8.275,y-2.337,0))
        for j in range(11):
            a = (j/10-.5)*1.937
            st.instance(bouquet,(side*5.527*cos(a),-6.998+5.527*sin(a),0),a,.717)
    parapet()
    lights()
