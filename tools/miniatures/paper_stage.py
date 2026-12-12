"""A twilight writing desk with a stitched ribbon, reading lamp and valley lights."""
from math import cos, sin, tau, pi
from random import Random

from binding import INK, CLOTH, GOLD, LIGHT, VELLUM
from model import Part, X, Y, frames


def ribbon(desk):
    """Trace the scarlet silk over the board, curling onto the tabletop."""
    p = Part('Bookmark',desk,(.632,0,0),finish='Silk')
    path = [(1.175,.119),(1.254,.119),(1.303,.113),(1.328,.097),
            (1.349,.077),(1.382,.041),(1.412,.022),(1.452,.012),
            (1.5,.008),(1.535,.008),(1.57,.013),(1.605,.021),
            (1.635,.02),(1.672,.013),(1.713,.008),(1.74,.008)]
    width = .087

    def silk(i,u):
        y,z = path[i]
        x = .19*(y-1.23)+u*width
        v = (1-abs(u))*max(0,(i-11)/4)*.073
        return (x,-y+v,z+.0034*cos(2*pi*u+.53*i))

    points = [silk(i,(j-6)/6) for i in range(len(path)) for j in range(13)]
    faces = []
    for i in range(len(path)-1):
        for j in range(12):
            k = i*13+j
            faces.append((k,k+13,k+14,k+1))
    p.add(points,faces,'C8271D')
    for s in (-1,1):
        p.line([silk(i,s*.884) for i in range(len(path))],.0029,LIGHT)
    for i in (12,13):
        p.line([silk(i,(j-6)/6) for j in range(13)],.0024,GOLD)


def table(scale):
    desk = Part('Walnut desk',scale=scale,finish='Walnut')
    for j in range(-4,5):
        color = ('64392A','80402A','76402F','693627')[j%4]
        desk.box((0,j*.776,-.099),(17,.775,.198),color,.009,seg=3)
    ribbon(desk)
    return desk
