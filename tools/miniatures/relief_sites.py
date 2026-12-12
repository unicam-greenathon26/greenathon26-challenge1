"""Match the landmark models from the walk with the overview cameras."""
from math import radians

from duomo import portico, tower
from landmarks import keep, sanctuary
from model import Part
from piazza import san_venanzio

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
