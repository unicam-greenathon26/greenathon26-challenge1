"""Street furniture and a model of San Venanzio for the walkable festival.

The basilica is an artist's interpretation in metres, based on the archive
photo (assets/photos/basilica-san-venanzio.jpg). Its origin sits on the
mapped wall. Blender -Y faces into the square, glTF +Z after export.
"""
from math import cos, sin, tau, pi, sqrt
from pathlib import Path
import sys
import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from model import Part, reset
from facades import workshops
from gardens import garden
from scenery import arch, bonfire, cypress, tree, CROWNS, CREAM, INK, WOOD, GOLD, LEAF, PINE, ROOF
from studio import save, export

IVORY = 'FBE8C9'
TRAVERTINE = 'EFC49A'
ROSE = 'CF8B63'
OAK = '6F402F'


def san_venanzio(p):
    p.box((0, 3.74, 5.76), (17.1, 8.56, 11.64), ROSE, .07)
    for j in range(5):
        p.box((0, -2.13, j*.146+.05), (18.7-j*.42, 6.42-j*.5, .18), TRAVERTINE, .03, seg=1)
    # Back wall, carved entrance and recessed oak double doors.
    for side in (-1, 1):
        for x in (4.8, 8.23):
            p.box((side*x, -.60, 5.35), (.54, .33, 10.1), TRAVERTINE, .045)
        p.box((side*5.7, -.62, 1.10), (5.62, .40, 1.2), TRAVERTINE, .043)
    arch(p, 0, -.62, .695, 4.52, 5.82, OAK, TRAVERTINE)
    arch(p, 0, -.76, .695, 3.78, 5.45, INK, IVORY)
    arch(p, 0, -.86, .695, 3.13, 5.13, OAK, ROSE)
    for side in (-1, 1):
        p.box((side*.713, -.94, 2.45), (1.39, .1, 3.48), WOOD, .03)
        for z in (1.55, 3.32):
            p.box((side*.713, -1.02, z), (1.12, .09, 1.45), OAK, .026)
        p.oval((side*.22, -1.12, 2.48), .111, GOLD, n=10)
    p.box((0, -1.025, 4.25), (3.63, .28, .23), TRAVERTINE, .03)

    # Central rose window with a stone rim, a wheel and twelve small lobes.
    for j, (r, color) in enumerate(((1.53, TRAVERTINE), (1.38, ROSE), (1.26, IVORY), (1.16, INK))):
        p.cylinder((0, -.71-j*.065, 8.22), r, .14, color, .034, (pi/2, 0, 0), 36)
    for j in range(12):
        a = tau*j/12
        p.stick((0, -1, 8.22), (1.19*cos(a), -1, 8.22+1.19*sin(a)), .052, TRAVERTINE, n=7)
        a += tau/24
        p.cylinder((.88*cos(a), -1, 8.22+.88*sin(a)), .148, .06, '7AB6B3', .013, (pi/2, 0, 0), 10)
    p.cylinder((0, -1.05, 8.22), .32, .21, CREAM, .038, (pi/2, 0, 0))

    # Six separate turned columns cast shadows across the steps and door.
    for j in range(6):
        x = (j-2.5)*3.16
        p.box((x, -3.27, .84), (1.21, 1.22, .39), IVORY, .039)
        p.turn((x, -3.27, 0), [(.99, .606), (1.16, .594), (1.22, .483), (2.43, .47),
                               (9.89, .38), (9.92, .441), (10.03, .44), (10.13, .542),
                               (10.26, .55)], IVORY, 20)
        p.box((x, -3.27, 10.32), (1.15, 1.16, .23), IVORY, .035)
    for z, w, h, color in [(10.58, 17.3, .32, IVORY), (11.01, 17.41, .56, TRAVERTINE),
                            (11.41, 17.82, .26, CREAM), (11.61, 18.18, .18, OAK)]:
        p.box((0, -.53, z), (w, 7.03, h), color, .034)
    p.cut([(-9.1, 11.7), (9.1, 11.7), (0, 15.06)], 1.43, 10.76, TRAVERTINE)
    for s in (-1, 1):
        p.stick((9.11*s, -4.06, 11.72), (0, -4.06, 15.06), .159, IVORY)
        p.box((s*4.58, 1.4, 13.53), (9.94, 11.16, .203), OAK, .03, (0, s*.354, 0))
    p.stick((0, -3.78, 15.06), (0, -3.78, 16.23), .064, GOLD)
    p.stick((-.379, -3.78, 15.824), (.379, -3.78, 15.824), .064, GOLD)

    # The single bell tower rises to the right of the pediment.
    p.box((6.28, 4.19, 14.66), (3.89, 3.86, 10.78), ROSE, .09)
    for z in (13.48, 16.93, 19.89, 20.25):
        p.box((6.28, 4.19, z), (4.33, 4.24, .24), TRAVERTINE, .05)
    for z in (13.76, 17.22):
        arch(p, 6.28, 2.2, z, 1.89, 2.39, INK, IVORY)
        p.turn((6.28, 1.99, z+.428), [(0, .6), (.112, .63), (.285, .44), (.94, .36), (1.11, .13)], GOLD)
        p.stick((6.28, 1.99, z+1.08), (6.28, 1.99, z+2.34), .07, OAK)
        p.oval((6.28, 1.99, z+.373), .143, OAK, n=9)
    p.turn((6.28, 4.19, 20.31), [(0, 3.19), (1.334, .23)], OAK, 4, rot=(0, 0, pi/4))


def bench(p):
    for x in (-.81, .81):
        # Paired cast-iron side frames, with two arm rests.
        for y in (-.221, .211):
            p.stick((x, y*1.41, -.065), (x, y, .49), .048, INK, 7)
        p.line([(x, -.257, .46), (x, -.237, .697), (x, -.16, .752), (x, .21, .76),
                (x, .24, .45), (x, -.25, .45)], .037, INK, 6)
        p.stick((x, .213, .391), (x, .381, 1.08), .052, INK, 7)
    for j in range(4):
        p.box((0, -.248+.156*j, .503), (2.31, .144, .084), 'B66532', .017, seg=1)
    for j in range(3):
        p.box((0, .222+j*.032, .723+j*.141), (2.31, .076, .129), WOOD, .018,
              (-.175, 0, 0), seg=1)
        for x in (-.81, .81):
            p.oval((x, .18+j*.032, .723+j*.141), .019, GOLD, n=5)


def lantern(p):
    p.turn((0, 0, 0), [(-.077, .25), (.151, .249), (.229, .184), (.727, .142),
                        (.847, .09), (2.88, .065), (3.08, .227)], INK, 10)
    for h, r in [(.24, .187), (.772, .157), (2.79, .098), (3.04, .234)]:
        p.cylinder((0, 0, h), r, .062, GOLD, .004, n=10)
    p.turn((0, 0, 3.066), [(0, .218), (.553, .323)], 'FFE798', 6)
    for i in range(6):
        a = i*tau/6
        p.stick((.221*cos(a), .221*sin(a), 3.059), (.328*cos(a), .328*sin(a), 3.626), .024, INK, 5)
    p.turn((0, 0, 3.58), [(0, .339), (.074, .412), (.142, .286), (.319, .068)], INK, 6)
    p.oval((0, 0, 3.945), .082, GOLD, n=9)


def pot(p, scale):
    def turned(profile, color):
        p.turn((0, 0, 0), [(z*scale, r*scale) for z, r in profile], color, 12)
    turned([(-.08, .36), (.1, .32), (.49, .447), (.54, .502), (.615, .502), (.64, .472)], ROOF)
    turned([(.41, .427), (.46, .449)], 'FFBA67')
    turned([(.544, .508), (.612, .505)], 'E97A3E')
    turned([(.635, .428), (.65, .427)], OAK)


def bouquet(p):
    pot(p, .85)
    for j in range(8):
        a = j*tau/8
        u, v = cos(a), sin(a)
        h = .679+.048*sin(a*3)
        p.oval((.27*u, .27*v, .612), (.262, .152, .131), PINE if j%2 else LEAF, (.051, .18, a), n=7)
        p.oval((.327*u, .327*v, h+.085), (.119, .108, .131), 'FF594A' if j%3 else 'FFF0BA', n=7)
    p.oval((0, 0, .741), (.246, .246, .209), LEAF, n=9)
    for j in range(4):
        p.oval((.137*cos(j*1.57), .137*sin(j*1.57), .93), .137, 'FF9036' if j%2 else 'FFF5CD', n=7)


def orange(citrus):
    pot(citrus, 1.75)
    tree(citrus, 0, 0, 4.1)
    for j in range(16):
        a = j*2.39996
        h = 2.45+.953*(j%3)/2
        # Intersect the radial ray with the outermost leaf cluster.
        radius = 0
        for x, y, z, r, _ in CROWNS:
            along = 4.1*(x*cos(a) + y*sin(a))
            across = 4.1*(x*sin(a) - y*cos(a))
            d = (4.1*r)**2 - across**2 - ((h-4.1*z)/.9)**2
            if d >= 0:
                radius = max(radius, along + sqrt(d))
        citrus.oval((radius*cos(a), radius*sin(a), h), .111, 'FF972D', n=7)


def avenue():
    # Keep the named components separate so Three can batch identical placements.
    evergreen = Part('Cypress', at=(-16, 0, 0))
    pot(evergreen, 1.51)
    cypress(evergreen, 0, 0, 5.85)
    citrus = Part('Orange', at=(-22, 0, 0))
    orange(citrus)
    bench(Part('Bench', at=(14, 0, 0)))
    lantern(Part('Lantern', at=(17, 0, 0)))
    bouquet(Part('Geranium', at=(19, 0, 0)))


def build():
    scene = reset(6)
    san_venanzio(Part('SanVenanzio'))
    avenue()
    workshops()
    garden()
    bonfire(Part('Bonfire', at=(0, -10, 0)))
    export(scene, 'piazza', HERE.parents[1]/'frontend/public/game/assets/stage', 12)
    save(scene, 'piazza', HERE/'renders', width=56, focus=8)


if __name__ == '__main__':
    build()
