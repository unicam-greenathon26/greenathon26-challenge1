"""Firewood, banks of embers and upward-moving sparks in the second chapter."""
from math import cos, sin, tau
from random import Random

from mathutils import Vector

from actors import BROWN, GOLD
from model import frames, Part


def hearth(p):
    rng = Random(53)
    for i in range(9):
        a = i*tau/9 + .034*sin(3*i)
        outward = Vector((cos(a),sin(a),0))
        length = rng.uniform(.882,.978)
        half = rng.uniform(.091,.123)
        slope = rng.uniform(.646,.708)
        down = Vector((0,0,-1))
        axis = -outward*cos(slope)-down*sin(slope)
        root = outward*(.234+length*cos(slope))-down*(.052+half*cos(slope))
        basis = axis.to_track_quat('Z','Y').to_matrix()

        # A rounded end, cut growth rings and a tapered charcoal tip.
        profile = [(0,.917*half),(.019,half),(.424,half),(.629,.933*half),
                   (.821,.081),(length,.06)]
        p.turn(root,profile,BROWN if i%2 else '713121',16,basis)
        for j,c in enumerate(['DC8743','8F4526','D98B4B','A74C25','D57A43']):
            p.cylinder(root-axis*(.001+j*.001),half*(.849-.169*j),.003,c,0,basis,16)
        for j in range(8):
            b = j*tau/8+rng.uniform(-.1,.1)
            offset = basis@Vector((cos(b),sin(b),0))
            along = axis*rng.uniform(.203,.47)
            start = root+offset*(half-.004)+axis*rng.uniform(.03,.179)
            p.stick(start,start+along,.011,rng.choice(['492722','86432A','693124']),6)
        tip = root+axis*length
        p.turn(tip,[(-.237,.093),(-.116,.085),(-.069,.072),(0,.065)],
               '352127',12,basis)

    coals = Part('Coals',p,finish='Light')
    for j in range(65):
        r = .652*((j+.5)/65)**.5
        a = j*2.39996
        width = rng.uniform(.054,.128)
        h = width*rng.uniform(.52,.91)
        x,y = r*cos(a),r*sin(a)
        # The lowest point of a tilted ellipsoid must rest above the stone.
        z = .0515+((h*cos(.226))**2+(width*sin(.226))**2)**.5
        tone = rng.choice(['67211B','DE4013','FF9C0B','DF2913','A3290D'])
        coals.oval((x,y,z),(width,.91*width,h),tone,(0,.226,a),n=10)
        p.oval((x,y,z+.016),(.88*width,.885*width,h),'432329',(0,.112,a),n=9)
