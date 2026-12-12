"""Low-poly garden trees for the openings beyond the street fronts."""
from math import cos, sin, tau

from model import Part, paint

BARK = '7E5139'


def crown(p, at, size, base, tip, angle=0, n=7):
    """Cool the lower leaves and catch warm light on the upper branches."""
    start = len(p.points)
    p.oval(at, size, base, (.11, -.09, angle), n=n)
    low, high = paint(base), paint(tip)
    for i in range(start, len(p.points)):
        u = max(0, min(1, .52 + .52*(p.points[i].z-at[2])/size[2]))
        p.colors[i] = tuple(a + (b-a)*u for a,b in zip(low, high))


def oak(p):
    p.turn((0,0,0), [(-.2,.51), (.61,.34), (2.34,.27,.25,-.17,.142),
                     (4.32,.19,.15,.13,.06)], BARK, 7)
    for i in range(5):
        angle = i*2.4
        x, y = cos(angle), sin(angle)
        h = 3.66 + .234*i
        p.stick((-.14,.12,2.1+.2*i), (1.72*x,1.72*y,h), .108, BARK, 5)
        crown(p, (1.52*x,1.52*y,h+.43), (1.67,1.46,1.46+.085*i),
              '25543F', ('90B34E','B6BF52','79AF54')[i%3], angle, 6)
    crown(p, (0,.09,5.86), (2.17,2.13,1.74), '387140', 'C6CF56', .4, 8)


def pine(p):
    p.turn((0,0,0), [(-.2,.43), (.49,.32), (3.4,.21,.23,.17,.08),
                    (5.18,.13,.11,-.11,.02)], '855235', 7)
    for i in range(5):
        a = i*tau/5
        x, y = cos(a), sin(a)
        h = 4.12 + .51*cos(a*3)
        p.line([(.165,.074,3.43), (1.24*x,1.24*y,h),
                (2.2*x,2.2*y,5.52)], [.16,.113,.063], BARK, 5)
        crown(p, (1.84*x,1.84*y,5.55+.21*i), (1.86,1.88,1.09),
              '24554E', '7CA352' if i%2 else '649740', a, 6)
    crown(p, (.21,-.19,6.83), (2.35,2.27,1.16), '396A4E', 'A3B947', .47, 7)


def spire(p):
    p.stick((0,0,-.24), (0,0,2.2), .21, BARK, 6)
    p.turn((0,0,0), [(1.27,.53), (2.45,.91), (4.71,.81), (7.18,.56),
                    (9.1,.22,.21,.13,.06), (9.8,.05,.05,.157,.066)], '28574A', 7)
    for i in range(3):
        t = i*2.4
        crown(p, (.42*cos(t), .42*sin(t), 3.24+i*1.41), (.64,.61,2.23),
              '1C5148', '4B8151', t, 5)


def hedge(p):
    for i in range(4):
        crown(p, (1.25*cos(2.4*i),.71*sin(2.4*i),.46),
              (1.34,.98,1.05-.12*(i%3)), '346642', 'B5BC52' if i%2 else '8BA748',
              .48*i, 6)


def box_border(p):
    """Three metres of clipped box and a pale limestone edging."""
    p.box((0,0,.033), (3.08,1.79,.235), '7B5237', .058, seg=1)
    for i, count, offset, length in [(0,6,.884,3.21), (1,3,1.52,1.606)]:
        for sign in (-1, 1):
            for j in range(count):
                d = ((j+.5)/count-.5)*length
                xy = (d,offset*sign) if not i else (offset*sign,d)
                p.box((*xy,.035), (length/count-.005,.181,.299),
                      ('D49E77','E0B68A','F4CA99')[(j+i+sign)%3],
                      .021, (0,0,i*tau/4), 1)
            xy = (0,.662*sign) if not i else (1.318*sign,0)
            start = len(p.points)
            p.box((*xy,.313), (2.976 if not i else 1.26,.356,.47),
                  '3B743F', .127, (0,0,i*tau/4), 2)
            for k in range(start,len(p.points)):
                if p.points[k].z > .43:
                    p.colors[k] = paint('86AF4B' if p.points[k].z < .51 else 'ADC853')


def roses(p):
    box_border(p)
    for i in range(5):
        h = .829 + .143*cos(2.59*i)
        x = (i-2)*.479
        crown(p, (x,0,h-.297), (.363,.507,.488), '164F3E', '77A443', .6*i, 7)
        for k in range(5):
            a = k*tau/5 + i*2.39
            r = .097+.025*sin(i*3+k)
            blossom = (x+.213*cos(a),.33*sin(a),h+.064+.026*cos(3*a))
            rot = (.88*-sin(a),.68*cos(a),a)
            colour = ('C82035','FF4655') if i%2 else ('E95263','FFA595')
            # A furled bud inside a scalloped skirt of petals.
            p.turn(blossom, [(-.86*r,.41*r),(.12*r,1.08*r),(.48*r,.95*r)],
                   colour[0], 15, rot, pleat=.15)
            p.turn(blossom, [(.37*r,.51*r),(.71*r,.697*r),(.92*r,.523*r)],
                   colour[1], 7, rot)
        p.oval((x,0,h+.164),.101,'FFDDD0', n=7)


def lavender(p):
    for i in range(3):
        x,y = .44*cos(i*2.39),.265*sin(i*2.39)
        crown(p, (x,y,.083), (.557,.47,.343), '164E42', '7CA880', 2*i, 7)
        for j in range(12):
            t = j*2.4
            reach = (j/11)**.5
            top = (x+.514*reach*cos(t), y+.436*reach*sin(t), .73-.29*reach+.06*cos(3*j+i))
            p.stick((x,y,.146), top, .016, '75A05B', n=4)
            p.oval(top, (.058,.058,.158), ('6945AB','B78BEA','9264DF')[(i+j)%3],
                   (-.65*reach*sin(t),.67*reach*cos(t),t), n=5)


def poppies(p):
    for i in range(8):
        a = i*2.4
        d = (i/7)**.5
        x,y = .67*d*cos(a),.45*d*sin(a)
        h = .303+.18*cos(4*a)
        crown(p, (x,y,.041), (.216,.162,.183), '3C6D33','A9C34D', a, 5)
        p.stick((x*.8,y*.8,0), (x,y,h), .015, '568539', n=4)
        bud = (x,y,h)
        rot = (.37*sin(a),.36*cos(a),a)
        p.turn(bud, [(-.037,.044),(.023,.116),(.059,.122)],
               'FF5635' if i%3 else 'FFDA6E', 8, rot, pleat=.12)
        p.turn(bud, [(.049,.05),(.083,.043),(.091,.022)],
               '642839' if i%3 else 'F89E17', 6, rot)


def garden():
    grove = Part('Giardino', at=(0, 7, 0))
    oak(Part('Quercia', grove, (-14, 0, 0)))
    pine(Part('Pino', grove, (14, 0, 0)))
    spire(Part('Cipresso', grove, (21, 0, 0)))
    hedge(Part('Siepe', grove, (19, -4.5, 0)))
    roses(Part('Roseto', grove, (-17, -4.7, 0)))
    lavender(Part('Lavanda', grove, (-13, -4.7, 0)))
    poppies(Part('Papaveri', grove, (-11, -4.7, 0)))
