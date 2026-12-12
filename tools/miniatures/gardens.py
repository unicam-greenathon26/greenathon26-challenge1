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


def garden():
    grove = Part('Giardino', at=(0, 7, 0))
    oak(Part('Quercia', grove, (-14, 0, 0)))
    pine(Part('Pino', grove, (14, 0, 0)))
    spire(Part('Cipresso', grove, (21, 0, 0)))
    hedge(Part('Siepe', grove, (19, -4.5, 0)))
