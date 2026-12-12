"""Roses trained around the festival garden, drawn for the final fly-through."""
from math import cos, sin, tau
from random import Random

from model import Part


def fan(p):
    """Three pairs of pointed leaflets, with a folded midrib."""
    for side in (-1,1):
        for i in range(3):
            reach = .204-.031*i
            z = .08*i
            tip = reach*side
            near = reach*.54*side
            top = [(0,0,z), (near,-.055,z+.044), (tip,-.028,z+.159),
                   (near,0,z+.182), (near,-.089,z+.11)]
            faces = [(j,(j+1)%4,4) for j in range(4)]
            if side<0:
                faces = [f[::-1] for f in faces]
            p.add(top,faces,('20553D','477A3E','779639')[i])


def flower(p, palette):
    """Outer skirt, five curling petals, dark throat and golden stamens."""
    outer,inner,core = palette
    p.turn((0,0,0),[(-.075,.052),(-.006,.115),(.056,.139),(.076,.124)],
           outer,20,pleat=.173)
    for i in range(5):
        a = i*tau/5
        p.oval((.066*cos(a),.066*sin(a),.081),(.046,.068,.047),inner,(0,.24,a),n=7)
    p.turn((0,0,.088),[(0,.066),(.035,.05),(.049,.024)],core,10,pleat=.088)
    for j in range(4):
        a = j*tau/4
        p.oval((.029*cos(a),.029*sin(a),.134),.014,'FFCC55',n=5)


def borders(street):
    rng = Random(4966)
    trellis = Part('Rosa rampicante')
    tones = (('B82039','EB4F63','941B34'),('FFACA2','FFE2C1','FF9367'),
             ('DF4659','FF7F84','A52244'))
    # The longest canes curl inward over the arch. Shorter ones
    # fill the corners of the beds or trail over a neighbouring cane.
    left = [(3.54,8.1,-3.81),(3.61,8.25,-2.14),(4.03,7.512,.73),
            (4.72,6.52,-1.02),(5.31,5.081,.72),(5.81,4.87,1.27),
            (6.53,7.33,2.1),(7.54,6.083,-.83),(8.2,5.66,1.03),(8.79,4.,.54)]
    right = [(3.778,8.42,-.661),(4.294,7.723,-2.45),(4.103,4.577,-.52),
             (5.275,4.436,.42),(6.011,5.993,.89),(7.154,6.87,1.512),
             (7.894,7.452,-1.018),(8.512,8.328,-.339),(8.956,7.497,.816)]
    for side,canes in [(-1,left),(1,right)]:
        for i,(base,peak,reach) in enumerate(canes):
            path = []
            count = round((peak+abs(reach))/.28)
            for j in range(count+1):
                t = j/count
                h = .073+(peak-.073)*sin(t*1.715)
                bend = t**5 if i<2 else t**1.4
                x = side*(base+.283*cos(6*t+i)+.194*sin(12*t+i)+reach*bend)
                y = 4.487+.163*cos(13*t-i)
                path.append((x,y,h if j else -.02))
            trellis.line(path,[.044-.023*j/count for j in range(count+1)],'405731',6)
            for j,(x,y,z) in enumerate(path):
                if z<.69:
                    continue
                for flip in (-1,1):
                    sprig = street.instance(fan,(x,y,z),0,rng.uniform(1.02,1.78))
                    sprig.rotation_euler = (rng.uniform(.03,.56),flip*rng.uniform(.36,1.35),
                                            rng.uniform(-.51,.51))
                if rng.random()<.835 and j<count:
                    continue
                # Keep the flowers in groups of two or three.
                tint = rng.choice(tones)
                for k in range(rng.randrange(2,4)):
                    dx = .206*cos(2.395*k+i)
                    dz = .201*sin(2.395*k+i)
                    bud = x+dx,y-.145,z+dz
                    trellis.stick((x,y,z),bud,.012,'537233',6)
                    bloom = street.instance(flower,bud,0,rng.uniform(.72,1.33),None,tint)
                    bloom.rotation_euler = (rng.uniform(.772,1.482),dx*1.72,k*2.39)
