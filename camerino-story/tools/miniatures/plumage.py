"""Ochre speckles and amber glass irises for the flight close-ups."""
from math import cos, sin, sqrt, tau

from mathutils import Matrix, Vector

from model import paint


def marking(part, origin, radii, longitude, latitude, size, colour, facets=None):
    """Align a feather marking to the local tangent of the oval."""
    direction = (sin(longitude)*cos(latitude),-cos(longitude)*cos(latitude),sin(latitude))
    at = Vector(origin)+Vector([r*c for r,c in zip(radii,direction)])
    normal = Vector([c/r for c,r in zip(direction,radii)]).normalized()
    east = Vector((0,0,1)).cross(normal).normalized()
    rot = Matrix((east,normal.cross(east),normal)).transposed()
    if facets:
        # Project onto the unsubdivided tabletop surface. A single flat
        # spot can otherwise disappear into the next triangular face.
        samples = []
        for i in range(-1,12):
            u,v = (0,0) if i<0 else (cos(i*tau/12),sin(i*tau/12))
            aim = at+rot@Vector((u*size*(1-.18*v),v*size*1.93,.042))
            p = facets.ray_cast(aim,-normal,.122)[0]
            if p is None:
                raise ValueError(f'No plumage beneath {part.obj.name} mark')
            samples.append(p+(.0027 if i<0 else .0012)*normal)
        part.add(samples,[(0,i+1,1+(i+1)%12) for i in range(12)],colour)
        return
    # The rounded head pulls inward slightly under subdivision. Let the
    # tip of each marking follow its surface like a brush stroke.
    at -= normal*(.0072 if radii[0]>.4 else .0057)
    part.oval(at,(size,size*1.93,.0038),colour,rot,n=14)


def skin(part,colour):
    from mathutils.bvhtree import BVHTree
    faces = [f for f in part.faces if part.colors[f[0]]==paint(colour)]
    return BVHTree.FromPolygons(part.points,faces)


def speckles(bird, head, tabletop=False):
    crown = skin(head,'B9632D') if tabletop else None
    breast = skin(bird,'FFF2D6') if tabletop else None
    for count,tilt,phase,radius,colour in (
        (17,.822,0,.018,'DE8B43'), (14,1.081,.5,.018,'E89B4E'),
        (10,1.326,0,.014,'D58143'),
    ):
        for k in range(count):
            angle = tau*(k+phase)/count
            marking(head,(0,0,0),(.531,.42,.465),angle,tilt-.068*cos(angle*4),
                    radius*(1+.085*sin(angle*5)),colour,crown)
    for k in (-1.5,-.5,.5,1.5):
        marking(bird,(0,-.112,.382),(.316,.27,.325),k*.368,-.512-.051*abs(k),
                .018,'EFB568',breast)


def iris(eye, side):
    """A graduated glass rim. Keep the two small catchlights above the pupil."""
    count = 64
    points,faces,colours = [],[],[]
    for i,(r,lo,hi) in enumerate((
        (.812,'271B21','3D2221'),(.861,'351D1B','A55121'),
        (.916,'472117','E59738'),(.962,'361918','B6631D'),(.984,'2A1714','54230E'),
    )):
        for j in range(count):
            angle = tau*j/count
            x,z = .146*r*cos(angle),.156*r*sin(angle)
            y = -.077-.077*sqrt(1-r*r)-.0028
            points.append((side*.212+x,y,z))
            warmth = (.5-.5*sin(angle))*(.92+.08*cos(26*angle))
            colours.append(tuple(a+(b-a)*warmth for a,b in zip(paint(lo),paint(hi))))
            if i:
                a = (i-1)*count+j
                b = (i-1)*count+(j+1)%count
                faces.append((a,a+count,b+count,b))
    # Close-up subdivision follows this vertex gradient into the edge.
    eye.add(points,faces,'341B1A')
    eye.colors[-len(points):] = colours
