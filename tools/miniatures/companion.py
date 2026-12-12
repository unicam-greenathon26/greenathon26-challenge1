"""Blender accessory and independent character clips for the festival walk."""
from math import cos, sin, pi
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from actors import GOLD, IVORY, LEATHER, CHESTNUT, DARK, owl_model
from model import Part, X, Y, finish, frames, parts, reset, restore_mobile_paint
from studio import studio
from walker import stash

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
    scroll = Part('Parchment',bag,(-.177,.607,.584),(0,0,-.249))
    scroll.cylinder((0,0,0),.103,1.52,PARCHMENT,.012,Y,22)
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
    perch = Part('Perch',bag,(-.686,.738,.677),(0,0,pi),.484)
    return bag,perch
