"""Stage the university side of Piazza Cavour for the street walk.

Artist's impression from the historic square, with a working sightline
through the gate to the inner arcade. The front faces Blender -Y.
"""
from argparse import ArgumentParser
from math import cos, sin, tau, pi
from pathlib import Path
from random import Random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))

from model import Part, X, frames, reset
from landmarks import arc, gallery
from studio import save, export

PALE = 'FFE5BD'
STONE = 'EFCB98'
SHADE = 'B18569'
OCHRE = 'DEA066'
CLAY = 'B85833'
PANE = '375160'
IRON = '323441'
TIMBER = '653C2B'
GOLD = 'EDB85D'
WIDTH = 21.2
GATE = 7.31


def opening(p, x, z, w, h, grille=False):
    """Projecting sandstone mouldings and a deep timber casement."""
    p.box((x,-.026,z),(w+.392,.13,h+.354),SHADE,.028,seg=1)
    p.box((x,-.085,z),(w,.066,h),TIMBER,0)
    for side in (-1,1):
        p.box((x+side*w*.25,-.113,z),(w*.424,.029,h*.934),PANE,0)
        p.box((x+side*w*.25,-.136,z+h*.281),(w*.424,.024,h*.341),'7399A1',0)
        p.box((x+side*(w*.5+.086),-.152,z),(.165,.23,h+.241),STONE,.024,seg=1)
    p.box((x,-.138,z+h*.109),(w,.071,.061),TIMBER,0)
    p.box((x,-.145,z),(.059,.071,h),TIMBER,0)
    for offset,span,thick,colour in [
        (-h/2-.07,.496,.14,PALE),(h/2+.065,.376,.129,STONE),
        (h/2+.163,.475,.073,PALE),
    ]:
        p.box((x,-.137,z+offset),(w+span,.321,thick),colour,.021,seg=1)
    if grille:
        for i in range(-2,3):
            p.box((x+i*w*.17,-.206,z),(.033,.039,h),IRON,0)
        for i in (-1,0,1):
            p.box((x,-.20,z+i*h*.333),(w,.044,.038),IRON,0)


def wing(p):
    """Three storeys on the left. The high state rooms face the square."""
    x0 = -WIDTH/2
    end = GATE - 3.14
    w = end-x0
    cx = x0+w/2
    p.box((cx,2.4,5.697),(w,4.8,11.67),OCHRE,.044,seg=1)
    for i in range(6):
        x = x0+(i+.5)*w/6
        opening(p,x,9.054,1.16,2.017)
        opening(p,x,5.321,.968,1.352)
        if i==4:
            p.box((x,-.061,1.48),(1.72,.23,3.012),TIMBER,.036)
            for s in (-1,1):
                p.box((x+s*.91,-.175,1.45),(.204,.334,3.03),STONE,.026,seg=1)
                for j in range(3):
                    p.box((x+s*.397,-.174,.58+j*.89),(.688,.075,.765),'8F5434',.038,seg=1)
                p.oval((x+s*.144,-.259,1.259),.069,GOLD,n=8)
            p.box((x,-.2,3.016),(2.103,.374,.197),PALE,.029,seg=1)
        else:
            opening(p,x,1.76,1.093,1.719,True)
            p.box((x,-.086,.283),(w/6,.285,.602),SHADE,.017,seg=1)
    for i in range(19):
        for x in (x0+.142,end-.152):
            p.box((x,-.134,.304+i*.579),(.466 if i%2 else .323,.276,.566),STONE,.017,seg=1)
    for z,depth,h,tone in [(7.524,.313,.118,PALE),(10.896,.47,.216,STONE),
                           (11.32,.576,.147,PALE)]:
        p.box((cx,-.087,z),(w+.165,depth,h),tone,.021,seg=1)
    for j in range(36):
        p.box((x0+.18+j*w/36,-.21,11.162),(.178,.32,.201),SHADE,.018,seg=1)
    # A shallow clay roof with raised courses above the eaves.
    p.box((cx,2.173,11.88),(w+.62,5.79,.187),CLAY,.042,rot=(.158,0,0))
    for j in range(52):
        x = x0-.16+j*(w+.32)/51
        p.stick((x,-.675,11.525),(x,4.989,12.432),.113,'D77442',n=7)
