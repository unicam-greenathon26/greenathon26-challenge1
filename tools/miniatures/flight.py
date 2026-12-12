"""Shoot Pip's trip over Camerino on location in five Blender miniatures."""
import argparse
from math import pi
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))

from actors import RED, BLUE, GREEN
from aerial import daylight, dolly, ridges
from cinema import closeups, render_frames
from festa import standard, PAIRS
from flight_path import fly, glider
from model import reset, Part, finish
from performance import noble, drummer
from piazza import san_venanzio, orange, lantern, bench, bouquet
from scenery import garland
from village import Street, compass, paving, porcelain


def banner(i,x,y,yaw,scale=1):
    pole = standard(('Sossanta','Di Mezzo','Muralto')[i],x,PAIRS[i],i*2.08)
    pole.obj.location.y = y
    pole.obj.rotation_euler.z = yaw
    pole.obj.scale = (scale,)*3


def departure(scene):
    pip = glider(scene,.484*.74,38)
    fly(pip,[
        (39,.538,-15.58,1.34,-2,2,1),
        (46,1.057,-15.83,1.977,-8,12,40),
        (55,1.754,-15.83,2.658,-5,18,98),
        (65,2.29,-15.34,3.376,-7,14,144),
        (85,2.628,-13.492,4.384,-5,7,187),
        (106,1.607,-10.845,5.336,-3,14,211),
        (126,-.08,-7.988,6.712,-9,-9,197),
        (145,-.397,-5.411,8.85,-14,-13,163),
    ])
    dolly(scene,'From the satchel',75,4.7,[
        (1,1.014,-18.747,1.61,.425,-15.51,1.55,-.181,0),
        (25,.939,-18.485,1.717,.466,-15.51,1.54,-.205,0),
        (37,.919,-18.564,1.802,.532,-15.546,1.604,-.093,.5),
        (46,1.151,-18.984,2.023,1.127,-15.87,2.167,-.181,2),
        (54,1.676,-19.58,2.392,1.831,-15.796,2.832,-.062,4.2),
    ])
    dolly(scene,'Up to the rose window',[(55,19),(79,20.5),(145,35)],4.75,[
        (55,2.38,-18.663,2.537,1.399,-15.464,3.661,-.29,3.2),
        (74,2.847,-17.94,3.573,1.87,-14.659,4.898,-.17,1.6),
        (99,1.322,-15.731,5.059,1.628,-11.453,6.115,0,-4),
        (124,-1.519,-12.753,6.71,.314,-8.179,7.284,0,-5),
        (145,-2.059,-9.084,8.764,.121,-5.223,9.039,-.36,1.4),
    ])
    daylight(scene,32,144,5.26,'FFDAA6',.091)
    ridges()
    st = Street(556)
    st.hillside()
    paving()
    compass((0,-13),5.41)
    san_venanzio(Part('San Venanzio'))
    flags = Part('Festa')
    for s in (-1,1):
        st.flank(s,14,-27,[(3,2,0),(3,2,0),(4,3,3),(3,2,1.3),(3,3,1)])
        st.avenue(s*11,-23,6,5)
        for y in (-7.15,-17.29):
            st.instance(lantern,(s*8.46,y,0))
            st.instance(orange,(s*6.86,y-1.42,0),s*.26,.91)
        st.instance(bench,(s*10.266,-10.971,0),-s*1.53)
        st.instance(bouquet,(s*9.944,-9.37,0))
        for i in range(3):
            y = -6.31-i*4.4
            banner((i+s)%3,s*5.856,y,-s*.937,1.13)
            drummer(None,(s*4.74,y-.994,0),.605,(RED,GREEN,BLUE)[i],(2*i+s)%4,-s*1.18,.36*i)
        noble(None,(s*2.295,-5.693,0),.68,'812E3F' if s>0 else BLUE,1 if s>0 else 2,-s*.21)
    for x1,x2 in [(-14,-7.89),(7.89,14)]:
        garland(flags,(x1,-3.552,7.29),(x2,-3.552,7.29),10,.78)


SHOTS = {
    'departure': departure,
}


def shoot(name,args):
    scene = reset(4)
    SHOTS[name](scene)
    finish(0)
    porcelain(scene)
    closeups(scene)
    scene.render.engine = 'CYCLES'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    render_frames(scene,name,args,list(SHOTS))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('scenes',nargs='*')
    parser.add_argument('--out',type=Path,default=HERE/'renders'/'flight')
    parser.add_argument('--frames',type=int,nargs='+')
    parser.add_argument('--metal',action='store_true')
    parser.add_argument('--width',type=int,default=1920)
    parser.add_argument('--samples',type=int,default=48)
    parser.add_argument('--replace',action='store_true')
    parser.add_argument('--save',action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    for chapter in args.scenes or SHOTS:
        if chapter not in SHOTS:
            parser.error('Unknown scene '+chapter)
        shoot(chapter,args)
