"""An enamel and pleated silk rosette for the six I spy discoveries."""
from math import cos, sin, tau, pi, exp
from model import Part, X, surface

GOLD, HONEY, GLINT = 'FFBD37', 'BB4D10', 'FFE888'
SILK, MARINE = 'D43C31', '153458'


def ring(metal, radius, depth, width, colour, count=72):
    points = [(radius*cos(tau*i/count), depth, radius*sin(tau*i/count))
              for i in range(count+1)]
    metal.line(points, width, colour)


def star(parent, angle, number):
    # A raised centre and ten triangular facets catch the light as Pip turns.
    at = (1.01*sin(angle), -.19, 1.01*cos(angle))
    shape = Part('Discovery %02d' % number, parent, at, finish='Gilt')
    points = [(0, -.076, 0), (0, .023, 0)]
    faces = []
    for i in range(10):
        a = i*tau/10
        radius = .159 if i % 2 == 0 else .084
        points.append((-sin(a)*radius, 0, cos(a)*radius))
        j, k = 2+i, 2+(i+1)%10
        faces.extend([(0,j,k),(1,k,j)])
    shape.add(points, faces, GLINT)
    # Ring out in order, then settle back against the enamel.
    for f in range(1,74,2):
        t = f - (24+4*number)
        bounce = exp(-.029*t*t)
        shape.key(f, at=(at[0],at[1]-.21*bounce,at[2]),
                  rot=(0,angle-.43*bounce,0), scale=1+.64*bounce)


def prize():
    gold = surface('Gilt').node_tree.nodes.get('Principled BSDF')
    gold.inputs['Metallic'].default_value = .38
    gold.inputs['Roughness'].default_value = .27
    enamel = surface('Enamel').node_tree.nodes.get('Principled BSDF')
    enamel.inputs['Roughness'].default_value = .31
    coin = Part('Explorer rosette')
    metal = Part('Rolled gold edge', coin, finish='Gilt')
    centre = Part('Midnight enamel', coin, finish='Enamel')
    # Polished, knurled edge with small round studs between the stars.
    metal.cylinder((0,0,0),1.236,.189,HONEY,.05,X,84)
    metal.cylinder((0,-.045,0),1.223,.136,GOLD,.045,X,84)
    centre.cylinder((0,-.084,0),1.144,.103,MARINE,.034,X,84)
    ring(metal,1.173,-.115,.027,GLINT)
    ring(metal,.83,-.135,.018,GOLD)
    centre.cylinder((0,-.122,0),.794,.064,'245482',.022,X,72)
    for i in range(72):
        a = i*tau/72
        metal.box((1.228*sin(a),.002,1.228*cos(a)),(.052,.073,.021),
                  GOLD,.009,(0,a,0),seg=1)
        if i % 12 in (4,6,8):
            metal.oval((sin(a),-.143,cos(a)), .044 if i%12==6 else .022, GOLD, n=10)
    for i in range(6):
        star(coin,i*tau/6,i+1)
    # Reverse bears the town's three little turrets and a stippled border.
    centre.cylinder((0,.093,0),1.104,.065,MARINE,.024,X,72)
    ring(metal,1.135,.097,.038,GOLD)
    for i in range(30):
        a = i*tau/30
        metal.oval((.959*sin(a),.126,.959*cos(a)),.03,GLINT,n=10)
    for i in [-1,0,1]:
        h = 1.14-.245*abs(i)
        metal.box((i*.407,.155,-.483+h/2),(.332,.114,h),GOLD,.044)
        for k in (-1,0,1):
            metal.box((i*.407+k*.124,.154,-.474+h),(.086,.112,.12),GOLD,.018)
        centre.box((i*.407,.213,-.765+h),(.094,.035,.151),MARINE,.028)
    metal.box((0,.161,-.54),(1.322,.158,.11),GOLD,.042)
    return coin


def silk(coin):
    # Folded satin loops and fishtail ribbons attached behind the disk.
    pleats = Part('Silk pleats', coin)
    for i in range(32):
        a = tau*i/32
        pleats.box((1.25*sin(a),.064,1.25*cos(a)),(.324,.103,.371),
                   SILK if i%2 else 'EE5239',.045,(-.045,a,.315))
        pleats.box((1.364*sin(a),.059,1.364*cos(a)),(.325,.116,.037),
                   'FFA036',.012,(-.045,a,.315),seg=1)
    for side in (-1,1):
        tail = Part('Grosgrain',coin,(side*.377,.167,-.784))
        tail.cut([(-.33,.2),(-.33,-1.401),(0,-1.15),(.33,-1.401),(.33,.2)],0,.064,SILK)
        for x in (-.243,.243):
            tail.box((x,0,-.635),(.039,.081,1.268),GOLD,.009)
        for i in range(15):
            tail.box((0,-.032,-.239-i*.061),(.013,.009,.038),'FDB461',.003,seg=1)
        for f in range(1,74,2):
            t = (f-1)/24
            sway = sin(t*9-.64*side)*exp(-1.32*t)
            tail.key(f, rot=(.11+.264*sway, -.431*side+.192*sway, .102*side-.12*sway))
