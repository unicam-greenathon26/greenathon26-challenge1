"""Match the landmark models from the walk with the overview cameras."""
from math import radians

from duomo import portico, tower
from landmarks import keep, sanctuary
from model import Part
from piazza import san_venanzio
from scenery import arch

# Survey positions in the game's local east/south metres. Three POIs come
# from backend/app/story/camerino_pois.json and three from town.json.
SITES = {
    'venanzio': (64.56, 17.59),
    'domenico': (-143, 1),
    'cavour': (-405, 223),
    'francesco': (-606, 287),
    'santamaria': (-776.18, 659.82),
    'rocca': (-790.8, 770.36),
}


def monuments(ridge):
    def front(name, x, y, angle, scale, lift=0):
        base = ridge.height(x, y)
        return Part(name, at=(x, y, base+lift), rot=(0,0,radians(angle)), scale=scale)

    # Six-column portico, aligned with the western end of the basilica.
    facade = front('San Venanzio', 34.2, -6.4, -112, 1.54)
    san_venanzio(facade)
    facade.box((0,-1.62,-1.2), (18.7,7.44,2.4), 'E6B787')

    # The same two ends of the portico as the cathedral in landmarks.js.
    cathedral = front('Duomo', -395.83, -213.35, -48.4, 5.2, .37)
    portico(cathedral)
    for side in (-1,1):
        tower(cathedral, side)
    cathedral.box((0,.63,-.474), (4.72,2.62,.948), 'DEA781')

    # The seated silhouette and stone pedestal at the centre of Piazza Cavour.
    monument = front('Sisto V', -405, -223, -48.4, 1.15, .41)
    for z, size, height in [(.21,3.8,.42),(.57,3.44,.32),(1.72,2.28,2.08),(2.88,2.84,.26)]:
        monument.box((0,0,z), (size,size,height), 'F7D6AD', .08)
    monument.box((0,.39,3.93), (1.72,.92,1.81), '29695D', .1)
    monument.turn((0,-.17,2.88), [(0,.75),(1.17,.71),(1.35,.49),(2.01,.57)], '376B61')
    monument.oval((0,-.2,5.17), .4, '31625B')

    church = front('Santa Maria in Via', -765.64, -646.81, 132, 4.12)
    sanctuary(church)
    church.box((0,1.08,-.41), (3.4,2.72,.84), 'CB8559')

    fort = front('Rocca', -798, -755, 6, 5.17)
    keep(fort)
    fort.box((0,.03,-.57), (4.798,1.31,1.14), 'C58C67')
    for side in (-1,1):
        fort.cylinder((side*2.412,0,-.58),.85,1.19,'C58C67',n=32)

    # A two-storey arcade along the north side of the former convent's court.
    cloister = front('San Domenico', -141.39, 42, 28, 1)
    cloister.box((0,.93,2.4), (38.84,4.7,11.8), 'EEC693', .1)
    cloister.box((0,.93,8.35), (39.5,5.08,.32), 'FFEBCC', .05)
    cloister.box((0,.93,8.85), (39.82,5.27,.33), 'C16045', .08, (radians(7),0,0))
    cloister.box((0,-1.7,8.54), (39.92,.34,.31), 'A2543B', .08)
    for i in range(-5,6):
        x = i*3.48
        arch(cloister,x,-1.47,.05,3,4.06,'403B33','FDE4B8')
        for side in (-1,1):
            cloister.box((x+.86*side,-1.48,6.37), (1.25,.25,1.79), '48565A', .05)
        cloister.box((x,-1.54,1.77), (.09,.16,3.54), 'B89A6E', 0)
    # A lower church wing, following the existing footprint facing the piazza.
    church = front('Sala di San Sebastiano', -139.75, .91, 31.7, 1)
    gable(church, 14.3, 26.48, 14, 2.67, -90)

    # Model the nave, stone portal and shorter tower within the block of
    # San Francesco. Small-scale interpretation of the municipal references.
    nave = front('San Francesco', -606.58, -289.32, 1, 1)
    gable(nave, 17.59, 41.3, 15.26, 3.86)
    for i, width in enumerate((5.94,5.29,4.57,3.87)):
        arch(nave,0,-.3-.1*i,.28,width,7.45-.43*i,
             ('F7D6A9','C3A979','FCE5C2','614335')[i],'FFECD0')
    for j in range(2):
        nave.cylinder((0,-.36-j*.15,11.56),2.02-.36*j,.3,('FFF2C9','426471')[j],
                      .09,(radians(90),0,0),n=20)
    flank = Part('Lancets',nave,(8.83,20,0),(0,0,radians(90)))
    for i in range(-2,3):
        arch(flank,i*6.4,-.14,8.44,2.4,5.61,'475C63','F5DDBC')
    tower_end = Part('Short bell tower',nave,(-11,34,0))
    tower_end.box((0,0,9.5), (7.36,7.36,21), 'E7B681', .12)
    tower_end.box((0,0,19.36), (8,8,.95), 'EED4AE', .1)
    tower_end.turn((0,0,19.94), [(0,5.83),(1.89,.23)], 'A75235', 4, rot=(0,0,radians(45)))
    for i in range(4):
        face = Part('Belfry',tower_end,rot=(0,0,radians(90*i)))
        for x in (-1.5,1.5):
            arch(face,x,-3.72,14.57,1.9,3.76,'56463A','F6DEB3')


def gable(base, width, length, height, pitch, yaw=0):
    hall = Part('Nave', base, (-length*.5,0,0) if yaw else (0,0,0), (0,0,radians(yaw)))
    hall.box((0,length/2,(height-4)/2), (width,length,height+4), 'E5BD92', .08)
    hall.box((0,length/2,height), (width+.59,length+.52,.51), 'FFE2B8', .07)
    wing = width/2+.5
    hall.cut([(-wing,0),(wing,0),(0,pitch)],length/2,length+.4,'C15B37',(0,0,height+.18))
    hall.cut([(-wing+.58,0),(wing-.58,0),(0,pitch-.38)],-.23,.1,'FDD4A6',(0,0,height+.18))
    hall.stick((0,-.32,height+pitch+.19),(0,length+.3,height+pitch+.19),.25,'E6905B')
