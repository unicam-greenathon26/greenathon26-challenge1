"""Three costumed runners and spectators for the flight past Santa Maria."""
from math import pi, tau
from random import Random

from actors import RED, GREEN, BLUE, IVORY, GOLD, Player
from festa import guest, PAIRS
from films import FPS, SHOT_FRAMES, stagger, strikes, STRIDES
from footrace import CYCLE, STANCE, running_pose, stride_path
from model import Part, linear

LINE = -18.04
STRIDE = .82/.326
CARPET = .021


def sprint(athlete, at, lane):
    """Plant against the fixed carpet for the entire contact interval."""
    x,y,z = at
    distance = STRIDE*STRIDES*athlete.body.obj.scale.x
    # The street cadence does not divide the shutter clock. Insert
    # subframes at the exact heel strike and toe release of both feet.
    ticks = {i/8 for i in range(8*SHOT_FRAMES+1)}
    for hit in strikes(lane):
        ticks.add(hit*FPS)
        ticks.add((hit*FPS+STANCE*SHOT_FRAMES/(CYCLE*STRIDES))%SHOT_FRAMES)
    for tick in sorted(ticks):
        f = 1+tick
        age = CYCLE*((tick*STRIDES/SHOT_FRAMES+stagger(lane))%1)
        targets = [stride_path(boot,(age+j*CYCLE/2)%CYCLE,STRIDE/CYCLE)
                   for j,(_,_,boot) in enumerate(athlete.legs)]
        athlete.body.key(f,at=(x,y-distance*tick/SHOT_FRAMES,z))
        running_pose(athlete,f,age,targets)
    linear([athlete.body,athlete.root, *(part for leg in athlete.legs for part in leg)])


def course():
    track = Part('Traguardo')
    track.box((0,-17.214,CARPET-.014),(6.37,27.398,.028),'BC392F',.006)
    for s in (-1,1):
        for x,w in [(2.857,.043),(3.031,.153),(3.136,.01)]:
            track.box((s*x,-17.214,.019),(w,27.398,.017),GOLD,.003)
        for k in range(75):
            y = -3.706-.3639*k
            track.box((s*2.694,y,.024),(.079,.079,.011),IVORY,.002,(0,0,pi/4),seg=1)
    # The stripe and diamonds are woven into the carpet. Keep both
    # threads below the 0.5 mm contact tolerance of the planted soles.
    for dy,w,c in [(-.351,.063,GOLD),(0,.386,IVORY),(.351,.063,GOLD)]:
        track.box((0,LINE+dy,CARPET-.0001),(5.76,w,.0005),c,0)
    for j in range(7):
        x = (j-3)*.775
        track.box((x,LINE,CARPET+.0001),(.178,.178,.0005),'AB4429',0,(0,0,pi/4))
    for s,cloth,look,lead in [(-1,BLUE,0,.027),(0,RED,1,.41),(1,GREEN,2,-.32)]:
        size = .64
        at = (1.66*s,-4.315-lead,CARPET)
        role = ('street-left','street-centre','street-right')[s+1]
        athlete = Player(None,at,size,cloth,look,role=role,satchel=False)
        sprint(athlete,at,s)


def audience():
    rng = Random(1584)
    for side in (-1,1):
        for i in range(15):
            style = 'court' if i in (0,6,9,13) else 'drums' if i%4==0 else 'wave'
            cloth,trim = PAIRS[((i//2)+side)%3]
            if style=='court':
                cloth,trim = rng.choice(['933845','2E507D','933C63']),GOLD
            x = side*rng.uniform(4.127,4.751)
            look = (i+side)%4
            person = guest('Applause',x,cloth,trim,look,style)
            # Give an outstretched arm room to pass the next spectator.
            arm = (-1 if look%2 else 1) if style=='wave' else 0
            person.obj.location.y = -4.74-i*1.407+.178*side*arm
            person.obj.rotation_euler.z = -side*rng.uniform(1.122,1.743)
            size = rng.uniform(.886,1.115)
            person.obj.scale = (size,)*3
            person.obj.location.z = .0011*size


def celebrate():
    """Tumbling paper arcs. Linear drag gives the falling pieces a terminal speed."""
    from math import exp, sin

    rng = Random(496)
    for i in range(156):
        ribbon = Part('Coriandoli')
        tone = rng.choice((IVORY,RED,GOLD,GOLD,BLUE,GREEN))
        width = rng.uniform(.041,.114)
        ribbon.box((0,0,0),(width,.009,width*1.72),tone,.002,seg=1)
        side = 1 if i%2 else -1
        start = rng.randint(94,117)
        vx = rng.uniform(2.54,8.35)
        vy = rng.uniform(-5.65,4.52)
        lift = rng.uniform(4.66,11.02)
        spin = rng.uniform(-9.612,10.405)
        fall = rng.uniform(2.931,4.397)
        phase = rng.random()*tau
        drag = 9.81/fall
        ribbon.key(1,scale=0)
        ribbon.key(start-1,scale=0)
        for f in range(start,148,2):
            t = (f-start)/24
            run = (1-exp(-drag*t))/drag
            x = side*(4.279-vx*run+.224*sin(t*9.67+phase)*t)
            y = LINE+vy*run+side*.893*t
            z = max(.097,1.914+(lift+fall)*run-fall*t)
            ribbon.key(f,at=(x,y,z),rot=(t*spin,phase+t*7.62,phase+t*spin*.67),scale=1)


def sole_edges():
    """Keep the contact plane when rounding the leather above it."""
    from model import paint, parts
    sole = paint('452729')
    for p in parts:
        if not p.obj.name.startswith('Boot'):
            continue
        mesh = p.obj.data
        creases = mesh.attributes.new('crease_edge','FLOAT','EDGE')
        for edge,value in zip(mesh.edges,creases.data):
            if p.colors[edge.vertices[0]]==sole:
                value.value = 1
