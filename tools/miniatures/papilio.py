"""An original swallowtail carved for the potted oranges in the palace."""
from math import cos, sin, tau

from mathutils import Quaternion, Vector

from flex import Sheet
from model import frames, Part, paint

DARK = '222033'
BUTTER = 'FFE766'
CREAM = 'FFEFA0'
BLUE = '2989D3'
RIM = (
    (.029,-.126),(.226,-.27),(.493,-.383),(.742,-.418),(.972,-.409),
    (.948,-.287),(.881,-.166),(.806,-.045),(.716,.059),(.624,.171),
    (.615,.302),(.548,.41),(.422,.484),(.274,.551),(.147,.564),(.051,.487),(.017,.34),
)
INK = tuple(map(paint,(DARK,BUTTER,CREAM,BLUE,'69C6F3','CDA236','F98027')))


def membrane(wing,side):
    """Trace each vein from the thorax. Scallop the margins between veins
    and raise the lighter cells along a shallow camber on both surfaces.
    """
    indices = {}

    def point(ray,k,row,face,colour):
        if k==6:
            ray,k = ray+1,0
        key = ray,k,row,face,colour
        if key in indices:
            return indices[key]
        u = k/6
        bow = sin(tau*.5*u)**2
        a,b = RIM[ray], RIM[min(ray+1,16)]
        rim = (1-.053*bow) if ray>=9 else 1-.012*bow
        radius = (.046,.222,.34,.463,.52,.634,.706-.049*bow,
                  .792+.021*bow,.843,.884-.036*bow,.914+.018*bow,.947,rim)[row]
        x = radius*(a[0]*(1-u)+b[0]*u)
        y = radius*(a[1]*(1-u)+b[1]*u)
        # A convex leading edge gives way to a swept, corrugated hindwing.
        z = .088*x*(1-x)-.127*y*y+.017*radius*bow+.0037*face
        indices[key] = len(wing.points)
        wing.points.append(Vector((side*x,y,z)))
        wing.colors.append(INK[colour])
        return indices[key]

    for ray in range(16):
        for k in range(6):
            def cell(row):
                if ray in (0,15) or row==11 or k==0 or (ray<4 and k==5):
                    return 0
                if ray<=3:
                    return 2 if row in (4,5,6,9) and k in (2,3,4) else 0
                if row==9:
                    return 2 if 1<k<5 else 0
                if row in (6,7) and ray>=9 and 1<k<5:
                    return 4 if row==6 else 3
                if row>=6:
                    return 0
                if row==0 or (row==1 and ray<9) or (ray<=5 and row==3):
                    return 0
                return 1 if row>2 else 5
            for row in range(12):
                colour = cell(row)
                for face in (-1,1):
                    q = [point(ray,k+u,row+r,face,colour)
                         for u,r in ((0,0),(0,1),(1,1),(1,0))]
                    wing.faces.append(tuple(q[::face*side]))
            for row in (0,12):
                q = [point(ray,k+u,row,n,0) for u,n in ((0,-1),(1,-1),(1,1),(0,1))]
                wing.faces.append(tuple(q[::(1 if row==12 else -1)*side]))
    for ray in (0,16):
        for j in range(12):
            q = [point(ray,0,j+r,n,0) for r,n in ((0,-1),(1,-1),(1,1),(0,1))]
            wing.faces.append(tuple(q[::(1 if ray==0 else -1)*side]))


def ocelli(wing,side):
    # A red eyespot by the abdomen and a tapered tail on each hindwing.
    wing.line([(.397*side,.45,-.005),(.43*side,.5,-.009),(.491*side,.635,-.023),
               (.512*side,.689,-.012),(.512*side,.699,-.008)],
              [.026,.011,.014,.016,.005],DARK,9)
    for face in (-1,1):
        for x,y,z,r,colour in ((.167,.411,.014,.071,DARK),(.17,.423,.02,.055,'FF4827'),
                                (.181,.43,.024,.033,'FF8A2A'),(.173,.384,.029,.026,DARK)):
            wing.oval((x*side,y,-.002+face*z),(r,r*.92,.012),colour,n=12)
