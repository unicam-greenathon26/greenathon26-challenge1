"""A miniature inspired by the organizer's photo of the basilica interior.

The aisle, barrel vault and hanging district colours are visual references.
Dimensions, lights, the gathering and fittings belong to the storybook.
"""
from math import cos, sin, tau, pi
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from model import Part, X, frames, paint, reset
from actors import BLUE, RED, DARK, GREEN, GOLD, IVORY, BROWN, SUN
from studio import export, light
from scenery import candle

MARBLE = 'F7DDBA'
SAND = 'DCA777'
OCHRE = 'AA5634'
BRASS = 'BD7323'
BAYS = [-9.6 + 3.2*i for i in range(9)]
PAIRS = [(RED, IVORY), (GREEN, DARK), (BLUE, IVORY)]


def floor(p):
    p.box((0, 3, -.127), (12.52, 26, .24), MARBLE, 0)
    for i in range(13):
        y = -9 + i*2
        p.box((0, y, -.033), (2.49, 1.84, .072), OCHRE, .012, seg=1)
        for side in (-1, 1):
            p.box((side*3.93, y, -.033), (4.72, 1.84, .072), 'C7794F', .012, seg=1)
            p.box((side*1.398, y, -.035), (.064, 2, .08), SAND, 0)
    for i in range(4):
        p.box((0, 14.19+i*.25, i*.132+.047), (7.2, 4.4, .14), MARBLE, .034, seg=1)
        p.box((0, 12.002+i*.25, i*.132+.061), (7.14, .053, .03), BRASS, 0)


def arcade(p, side):
    x = 3.82*side
    p.box((6.24*side, 2.75, 2.84), (.39, 26, 5.85), SAND, 0)
    p.box((5.12*side, 2.75, 5.52), (2.91, 26, .376), MARBLE, 0)
    for y in BAYS:
        p.box((x, y, .207), (.81, .81, .42), SAND, .031, seg=1)
        p.turn((x, y, .38), [(0, .396), (.134, .389), (.21, .316), (.34, .277),
                            (4.02, .231), (4.11, .26), (4.26, .359)], MARBLE, 14)
        p.cylinder((x, y, 4.53), .32, .078, GOLD, 0, n=14)
        p.box((x, y, 4.71), (.808, .791, .191), MARBLE, .02, seg=1)
        p.box((5.964*side, y, 2.35), (.264, .59, 4.74), MARBLE, .031, seg=1)
    for z, w, h, color in [(4.91, .926, .236, MARBLE), (5.16, .764, .322, SAND),
                            (5.36, .953, .102, IVORY), (5.49, .942, .198, MARBLE)]:
        p.box((x, 2.82, z), (w, 26, h), color, .025, seg=1)


def vault(p):
    # Faceted coffers along the inner face of a half cylinder.
    n = 15
    step = pi/n
    for j in range(n):
        a = (j+.5)*step - pi/2
        def slab(radius, y, size, color, bevel=0):
            p.box((radius*sin(a), y, 5.52+radius*cos(a)), size, color, bevel, (0, a, 0), seg=1)
        slab(3.887, 2.68, (.857, 26, .198), MARBLE)
        for y in BAYS:
            slab(3.708, y, (.817, .335, .195), SAND, .013)
            slab(3.592, y, (.772, .16, .087), IVORY, .015)
        for y in BAYS[:-1]:
            for delta in (.848, 2.348):
                slab(3.764, y+delta, (.619, 1.222, .059), 'E6B987', .021)
                slab(3.736, y+delta, (.478, 1.04, .043), MARBLE, .018)


def sanctuary(p, luminous):
    p.box((0, 15.485, 4.75), (13.47, 1.04, 9.91), 'E1AB7E', 0)
    for i, (radius, tone) in enumerate([(2.63, MARBLE), (2.39, SAND), (2.28, GOLD), (2.18, IVORY)]):
        p.cylinder((0, 14.82-i*.14, 6.17), radius, .19, tone, .032, X, n=40)
    for j in range(16):
        a = j*tau/16
        p.stick((0, 14.142, 6.17), (2.14*cos(a), 14.142, 6.17+2.14*sin(a)), .086, BRASS, 8)
        b = a + tau/32
        luminous.oval((1.45*cos(b), 14.31, 6.17+1.45*sin(b)), (.55, .159, .212),
                      SUN if j%2 else IVORY, (0, -b, 0), n=10)
    p.cylinder((0, 14.06, 6.17), .69, .323, GOLD, .046, X, n=28)
    p.box((0, 13.635, 1.78), (2.213, .352, 2.48), RED, .107)
    for x in (-1.174, 1.174):
        p.cylinder((x, 13.61, 1.875), .149, 2.697, GOLD)
    p.turn((0, 13.597, 3.06), [(0, 1.468), (.147, 1.471), (.312, 1.105),
                                (.57, .683), (.99, .106)], RED, 40, pleat=.05)
    for z in (3.104, 3.174):
        p.cylinder((0, 13.6, z), 1.556, .056, GOLD, .024, n=32)
    p.stick((0, 13.59, 4.02), (0, 13.59, 4.625), .05, BRASS)
    p.stick((-.212, 13.59, 4.46), (.212, 13.59, 4.46), .043, BRASS)


def chandelier(base, y):
    p = Part('Chandelier', base, (0, y, 9.04))
    p.stick((0, 0, 0), (0, 0, -2.732), .034, BRASS)
    p.turn((0, 0, -2.95), [(0, .056), (.199, .281), (.269, .21), (.614, .083)], GOLD)
    lamps = Part('Warm glass', p, finish='Light')
    for j in range(10):
        a = j*tau/10
        x, v = cos(a), sin(a)
        p.line([(.172*x, .172*v, -2.65), (.792*x, .792*v, -2.81),
                (x, v, -2.782), (1.094*x, 1.094*v, -2.53)], .032, BRASS, 7)
        p.cylinder((1.094*x, 1.094*v, -2.51), .124, .094, GOLD, .023, n=10)
        lamps.oval((1.094*x, 1.094*v, -2.33), (.098, .098, .143), 'FFDE90', n=10)
        p.oval((.766*x, .766*v, -2.914), (.053, .053, .114), GOLD, n=8)
    for frame, t in frames(4):
        p.key(frame, rot=(.018*cos(t+y), .027*sin(t*2+y*.64), .045*sin(t)))


def fabric(p, side, row, pair):
    # A softly pleated two-colour hanging, tied at the top. The folds are
    # actual surfaces and the tiny rotations pivot at the brass rod.
    y = BAYS[row]
    hanger = Part('Silk', p, (2.976*side, y, 4.782))
    p.stick((2.29*side, y, 4.808), (3.77*side, y, 4.808), .04, BRASS)
    p.oval((2.29*side, y, 4.808), .075, GOLD, n=10)
    for j in range(24):
        def hem(i):
            return (-.546+i*.0455, .054*cos(pi*i/3), -2.493+.064*cos(pi*i/12))
        a, b = hem(j), hem(j+1)
        hanger.add([a, b, (b[0], b[1]*.55, .019), (a[0], a[1]*.55, .019)], [(0, 1, 2, 3)], pair[j//12])
        hanger.stick(a, b, .025, GOLD, n=5)
        if j%3 == 0:
            hanger.stick(a, (a[0], a[1], a[2]-.083), .014, BRASS, n=5)
    hanger.cylinder((0, -.081, -1.45), .212, .048, GOLD, .016, X, 16)
    hanger.cylinder((0, -.117, -1.45), .169, .039, pair[0], .012, X, 16)
    for i in range(6):
        a = i*tau/6
        hanger.oval((.095*sin(a), -.145, -1.45+.095*cos(a)), .033, IVORY, n=6)
    for f, t in frames(6):
        hanger.key(f, rot=(.023*sin(2*t+y), .012*cos(3*t-row), -.071*side))


def lights(p):
    for sign in (-1, 1):
        for j in range(3):
            x = sign*(1.68+.463*j)
            h = 2.71-.48*j
            p.turn((x, 13.02, .512), [(0, .262), (.108, .244), (.214, .075),
                                       (h-.177, .061), (h, .19)], BRASS, 14)
            candle(p, x, 13.02, h+.512, .43+.12*cos(j*2.7))
        for row in range(2, 8):
            fabric(p, sign, row, PAIRS[(row+2)%3])


def studio(scene, folder):
    folder.mkdir(exist_ok=True, parents=True)
    data = bpy.data.cameras.new('Aisle')
    eye = bpy.data.objects.new('Aisle', data)
    scene.collection.objects.link(eye)
    eye.location = (0, -7, 1.83)
    eye.rotation_euler = (Vector((0, 4.6, 2.31))-eye.location).to_track_quat('-Z', 'Y').to_euler()
    data.lens = 21
    scene.camera = eye
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1000
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.world = bpy.data.worlds.new('Sky')
    scene.world.color = (.64, .79, .93)
    for y in (-4.2, 2.35, 8.86, 13.9):
        light('Clerestory', (.296, y, 5.6), 'FFF5D4', 570, 4.74, (0, y, 1))
        light('Reflected', (0, y, 3.98), 'FFE2C9', 385, 4.53, (0, y, 8))
    scene.render.filepath = str(folder/'navata.png')
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/'navata.blend'), compress=True)


if __name__ == '__main__':
    scene = reset(8)
    hall = Part('Navata')
    glass = Part('Window', hall, finish='Light')
    floor(hall)
    for side in (-1, 1):
        arcade(hall, side)
    vault(hall)
    sanctuary(hall, glass)
    lights(hall)
    for y in (1.6, 8.0):
        chandelier(hall, y)
    export(scene, 'navata', HERE.parents[1]/'frontend/public/game/assets/stage', 12)
    studio(scene, HERE/'renders')
