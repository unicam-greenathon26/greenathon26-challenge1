"""Small reliefs stitched onto the three festival standards."""
from math import cos, sin

from actors import BLUE, BROWN, GOLD, GREEN, INK, IVORY, LEATHER, RED, SUN
from shopfront import lettering

OCHRE = 'DF842A'
MILK = 'FFFDF0'


def stitch(flag, points, width, colour, level=.052):
    flag.line([(x,-level,-v) for x,v in points],width,colour,n=7)


def patch(flag, x, v, w, h, colour, angle=0, level=.052):
    flag.oval((x,-level,-v),(w,.014,h),colour,(0,angle,0),n=14)


def sossanta(flag, panel):
    # Three sunlit hills and a white dove coming in to land.
    for i in (-1,1,0):
        centre = i*.123
        top = .814+.08*abs(i)
        rows = []
        for j in range(10):
            u = j/9
            half = .012+.097*(1-(1-u)**1.37)**.5
            rows.append((centre-half,centre+half,top+(1.057-top)*u))
        panel(flag,rows,OCHRE if i else GOLD,.049 if i else .064,.011,7)
        stitch(flag,[(centre-.068,top+.094),(centre-.046,top+.052),(centre-.021,top+.034)],
               [.007,.012,.008],SUN,.06 if i else .078)
    for i in (0,1):
        stitch(flag,[(-.09+.068*i,.723),(-.072+.068*i,.817),(-.11+.068*i,.837)],
               .014,GOLD)
    for i in range(-1,2):
        patch(flag,.177,.719+i*.037,.101,.027,IVORY,.118+i*.246,.049)
    patch(flag,-.042,.681,.172,.095,IVORY,.115,.063)
    patch(flag,-.169,.587,.074,.082,MILK,-.224,.066)
    patch(flag,-.246,.595,.05,.021,GOLD,-.162,.064)
    patch(flag,-.185,.569,.017,.018,INK,0,.082)
    for i in range(3):
        patch(flag,.062+i*.036,.598+i*.045,.142-i*.012,.043,
              MILK if i!=1 else IVORY,-.8+i*.127,.08)


def muralto(flag):
    # A fan of three ears of wheat. Each grain follows its own stalk.
    for i in (-1,0,1):
        def kernel(x,d):
            a = i*.413
            return (x*cos(a)+d*sin(a),.93+x*sin(a)-d*cos(a))
        stitch(flag,[kernel(0,d) for d in (-.166,0,.148,.3,.475-.09*abs(i))],.012,GOLD)
        for j in range(4):
            for side in (-1,1):
                u,v = kernel(.035*side,.166+j*.061-.045*abs(i))
                patch(flag,u,v,.021,.054,SUN if side>0 else GOLD,
                      .413*i+.65*side,.06)
        u,v = kernel(0,.414-.044*abs(i))
        patch(flag,u,v,.023,.064,SUN,.413*i,.06)
    patch(flag,0,.926,.093,.027,IVORY,.085,.076)
    patch(flag,0,.949,.091,.022,GOLD,-.127,.074)


def mezzo(flag, panel):
    # The ceppo is bound in the middle and suspended from a narrow cord.
    panel(flag,[(-.331,.331,.428),(-.331,.331,.573)],GREEN,.051,.011,18)
    lettering(flag,'MEDIUM',-.49,y=-.073,size=.104,depth=.005,color=IVORY)
    stitch(flag,[(0,.578),(0,.68),(0,.82)],.017,BROWN)
    panel(flag,[(-.221,.218,.76),(-.215,.218,.912)],LEATHER,.052,.016,16)
    for i in range(3):
        stitch(flag,[(-.177+.056*j,.794+.04*i+.012*sin(i*3+.97*j)) for j in range(8)],
               .009,'C37943',.072)
    patch(flag,-.219,.833,.051,.077,OCHRE,0,.069)
    patch(flag,-.216,.83,.03,.044,BROWN,0,.081)
    for i in (-1,1):
        stitch(flag,[(0,.738),(.068*i,.653),(.112*i,.67),(.084*i,.716),
                     (.014*i,.75),(.019*i,.924),(.062*i,.99),(.05*i,1.065)],
               .016,GOLD,.088)
    patch(flag,0,.734,.039,.037,SUN,0,.094)


def embroidery(flag, index, panel):
    for k,color in enumerate([GOLD,(RED,BLUE,IVORY)[index]]):
        def row(u):
            s = max(0,(u-.48)/.52)
            w = (.407-.032*k)*(1-.99*s**2.46)**.88
            v = .331+.044*k+u*(.939-.105*k)
            return -w,w,v
        panel(flag,[row(j/26) for j in range(27)],color,.018+k*.014,.008,20)
    if index == 0:
        sossanta(flag,panel)
    elif index == 1:
        muralto(flag)
    else:
        mezzo(flag,panel)
    for sign in (-1,1):
        for j in range(2):
            x = sign*(.091+.087*j)
            v = 1.571+.085*j
            patch(flag,x,v,.025,.052,GOLD,.615*sign,.018)
    stitch(flag,[(0,1.457),(.051,1.576),(0,1.705),(-.051,1.576),(0,1.457)],.011,GOLD,.023)
