"""Concertina cards for the imaginary miniature of Camerino inside Pip's book."""
from math import cos, sin, tau, pi

from model import Part, X, frames
from paper_fold import Fold, opening
from binding import INK, GOLD, LIGHT, VELLUM, PALE, RUST


def card(pages, name, x, a, c, strips):
    """Fold a rigid cut-out on the near leaf using stays on the moving cover."""
    hinge,far = pages
    folded = Fold(a,c)
    panel = Part(name,hinge,(x,-a,0),finish='Paper')
    glue = Part('Pasted joints',hinge,finish='Paper')
    seams = Part('Hinged tabs',far,finish='Paper')
    for offset in strips:
        tab = x+offset
        glue.box((tab,-a+.028,-.019),(.082,.069,.005),PALE,.001)
        glue.box((tab,-a+.002,-.009),(.079,.005,.021),VELLUM,.0006)
        seams.box((tab,folded.b+.028,-.019),(.074,.061,.005),PALE,.001)
        seams.box((tab,folded.b+.001,-.014),(.07,.004,.008),VELLUM,.0006)
        panel.box((offset,.007,c+.015),(.068,.006,.034),PALE,.001)
        stay = Part('Paper hinge',hinge,finish='Paper')
        stay.box((0,folded.length/2,0),(.066,folded.length,.004),'E6BF83',.001)
        for f,_ in frames(1):
            lean,(y,z),pitch = folded.pose(opening(f))
            stay.key(f,at=(tab,y,z),rot=(pitch,0,0))
    for f,_ in frames(1):
        panel.key(f,rot=(folded.pose(opening(f))[0],0,0))
    return panel
