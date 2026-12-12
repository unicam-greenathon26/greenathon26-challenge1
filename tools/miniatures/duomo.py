"""An original tabletop study of the cathedral facing Piazza Cavour.

The web walk also uses the central Duomo assembly at street scale. Keep the
storybook plinth, plants and Pip outside it. All fronts face Blender -Y.
"""
from math import cos, sin, tau, pi
from model import Part, X, frames
from scenery import stage, arch, roof, cypress, shrub, flowers, volume
from actors import DARK, GOLD, IVORY, BROWN, RED, BLUE, owl

ROSE = 'E99973'
BRICK = 'BE6048'
CREAM = 'FFDFB1'
LIGHT = 'FFF2DA'
SAND = 'DB9969'
INLAY = 'A75547'
SLATE = '34485D'
VERDIGRIS = '58777C'
PANE = '344A59'


def portico(p):
    """Five true openings, cream trim and the raised front steps."""
    p.box((0,1.024,1.194),(4.53,1.407,2.38),ROSE,.025)
    p.box((0,.068,1.844),(4.574,.629,1.064),ROSE,.016)
    for i in range(3):
        p.box((0,-.157+i*.111,.015+i*.054),(4.94-.118*i,1.099-.224*i,.082),
              CREAM if i>0 else SAND,.016,seg=1)
    r, spring = .364, .903
    for i in range(-2,3):
        x = i*.9
        # The intrados continues through the depth of the wall.
        contour = [(x-r*cos(j*pi/18),spring+r*sin(j*pi/18)) for j in range(19)]
        p.cut(contour+[(x+r,1.356),(x-r,1.356)],.009,.489,ROSE)
        p.line([(x-r,-.244,.142), *((u,-.244,z) for u,z in contour),
                (x+r,-.244,.142)],.022,CREAM,6)
        for side in (-1,1):
            p.box((x+side*(r+.02),-.245,.896),(.107,.101,.048),LIGHT,.007,seg=1)
        p.box((x,-.242,1.282),(.091,.085,.081),CREAM,.008,seg=1)
        # Recessed doors, panels and fanlights visible through each bay.
        arch(p,x,.286,.149,.551,1.008,PANE,BRICK)
        for side in (-1,1):
            p.box((x+side*.126,.242,.488),(.233,.067,.669),BROWN,.009,seg=1)
            for k in range(2):
                p.box((x+side*.126,.196,.323+k*.318),(.163,.029,.236),'8D4632',.009,seg=1)
            p.oval((x+side*.048,.152,.509),.018,GOLD,n=6)
        p.box((x,-.249,1.788),(.486,.066,.829),CREAM,.014,seg=1)
        p.box((x,-.286,1.803),(.382,.053,.695),BROWN,.011,seg=1)
        p.box((x,-.315,1.804),(.335,.022,.625),PANE,0)
        p.box((x,-.33,2.033),(.339,.013,.162),VERDIGRIS,0)
        p.box((x,-.342,1.808),(.019,.02,.641),SAND,0)
        for z in (1.683,1.937):
            p.box((x,-.342,z),(.349,.025,.02),SAND,0)
        for z in (1.421,2.203):
            p.box((x,-.299,z),(.572,.15,.057),LIGHT,.009,seg=1)
        for j in range(-3,4):
            p.box((x+j*.077,-.389,1.503),(.022,.035,.16),CREAM,0)
        p.box((x,-.383,1.588),(.572,.064,.043),LIGHT,.005,seg=1)
    for j in range(6):
        x=(j-2.5)*.9
        p.box((x,.035,.747),(.18,.553,1.223),ROSE,.009,seg=1)
        p.box((x,-.274,1.308),(.125,.144,2.195),LIGHT,.011,seg=1)
        for z,w,h,c in [(.219,.185,.182,CREAM),(.342,.157,.064,LIGHT),
                        (1.366,.152,.072,CREAM),(2.263,.176,.097,SAND),(2.326,.229,.056,LIGHT)]:
            p.box((x,-.286,z),(w,.202,h),c,.008,seg=1)
    for z,col,w,d,h in [(1.372,CREAM,4.676,.105,.059),(2.382,CREAM,4.717,.164,.081),
                        (2.454,LIGHT,4.791,.235,.061),(2.499,BRICK,4.845,.25,.041)]:
        p.box((0,-.241,z),(w,d,h),col,.009,seg=1)
    for y,z,w,h,col in [(-.287,2.349,1.612,.61,LIGHT),(-.367,2.392,1.351,.478,SAND),
                        (-.442,2.435,1.154,.371,ROSE)]:
        p.cut([(-w,z),(w,z),(0,z+h)],y,.162,col)
    for j in (-1,1):
        p.stick((j*1.624,-.382,2.345),(0,-.382,2.983),.039,CREAM,8)
    p.box((0,-.418,2.362),(3.221,.218,.051),LIGHT,.009,seg=1)
    p.cylinder((0,-.534,2.572),.119,.043,CREAM,.01,X,n=22)
    p.cylinder((0,-.559,2.572),.084,.019,BRICK,.005,X,n=20)
    p.stick((0,-.363,2.974),(0,-.363,3.271),.021,GOLD,8)
    p.stick((-.092,-.363,3.166),(.092,-.363,3.166),.021,GOLD,8)
    roof(p,0,.724,2.404,4.62,1.923,.499)
    for side in (-1,1):
        for i in range(3):
            y=.512+i*.47
            p.box((side*2.267,y,1.627),(.042,.264,.549),BRICK,.014,seg=1)
            p.box((side*2.294,y,1.638),(.026,.193,.458),PANE,0)
        for z in (.426,2.333):
            p.box((side*2.276,.817,z),(.095,1.77,.079),CREAM,.009,seg=1)
