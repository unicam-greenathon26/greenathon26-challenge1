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
    # Charred core under the leaning logs, with glowing fissures between
    # the layers. Its upper rim supports their narrow ends.
    for i,r in enumerate([.469,.41,.327,.278,.235]):
        z = .111+i*.116
        p.turn((0,0,z),[(-.057,r-.02),(.004,r+.013),(.051,r)],'402426',14,pleat=.076)
        coals.turn((0,0,z),[(.024,r-.036),(.06,r),(.092,r-.06)],
                   'FF5E0A' if i%2 else 'EA2907',14,pleat=.12)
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


def sparks(p):
    from expressions import smooth
    from model import linear
    rng = Random(829)
    for i in range(32):
        spark = Part('Ember',p,finish='Light')
        size = rng.uniform(.009,.023)
        colour = rng.choice([GOLD,'F5550E','FFCF39','FF9E15','FED46A'])
        spark.oval((0,0,0),(size,size,size*rng.uniform(1.22,2.38)),colour,n=8)
        lifetime = rng.choice([48,48,72,36])
        release = rng.randrange(lifetime)
        angle = rng.uniform(0,tau)
        reach = rng.uniform(1.347,2.855)
        drift = rng.uniform(.118,.394)
        for f,t in frames(1):
            tick = (f-1+release)%lifetime
            u = tick/lifetime
            w = angle+u*5.77+.398*sin(u*9)
            # Initially entrained in the plume, cooling and slowing above it.
            height = .518+reach*u*(1.585-.585*u)
            radius = .283+drift*u
            x = radius*cos(w)+.169*sin(t*3+angle)*u
            y = radius*sin(w)-.164
            flicker = .833+.178*sin(t*17+angle)+.223*cos(t*25)
            visible = smooth((tick-1)/5)*smooth((lifetime-2-tick)/13)
            spark.key(f,at=(x,y,height),rot=(.749*cos(w),-.817*sin(w),0),
                      scale=max(.0001,flicker*visible))
        linear([spark])
