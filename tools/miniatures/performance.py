"""Rehearsed motions in local coordinates for the joint hierarchy in actors.py."""
from math import acos, atan2, cos, hypot, pi, sin, tau

from actors import GOLD, IVORY, LEATHER, SUN, BROWN, Player
from model import frames, paint


def roll_sole(foot, pitch, release):
    # World height of the lowest vertex of the pitched boot. Rest the sole
    # directly on the road and rotate about the toe when lifting the heel.
    c, s = cos(pitch), sin(pitch)
    clearance = -min(p.y*s + p.z*c for p in foot.points)
    roll = (.303*(1-c) + .162*s) * (1-release)**3 if pitch > 0 else 0
    return clearance+.001, roll


def stride(player, running=True, cycles=9, phase=0, fit_soles=False):
    """Solve the two leg joints from the foot path. The foot moves at constant
    speed through the contact interval. Lift the heel before bringing it forward.
    """
    contact = .326 if running else .53
    reach = .41 if running else .295
    for f,t in frames(1):
        angle = t*cycles+phase
        wave = cos(2*angle-tau*contact)
        hip = (.969-.077*wave) if running else (.996+.039*wave)
        player.root.key(f,at=(.029*sin(angle),0,hip))
        player.top.key(f,rot=(-.181+.034*wave if running else -.044,.033*sin(angle),.146*cos(angle)))
        player.head.key(f,rot=(-.015-.066*wave if running else -.086,.025*cos(angle),-.188*cos(angle)))
        for j,((thigh,shin,foot),(upper,lower)) in enumerate(zip(player.legs,player.arms)):
            side = j*2-1
            u = (angle/tau+j*.5) % 1
            sweep = -cos(tau*u)
            amp = .783 if running else .376
            upper.key(f,rot=(amp*sweep+(.416 if running else .084),-side*.245,.09*side))
            lower.key(f,rot=(-1.414+.214*sweep if running else -.38+.16*sweep,0,0))
            if u < contact:
                frac = u/contact
                y = reach*(2*frac-1)
                pitch = max(0,(frac-.64)/.36)*(.684 if running else .317)
                ankle = .176+.136*pitch
            else:
                frac = (u-contact)/(1-contact)
                flight = sin(frac*pi)
                y = reach*cos(pi*frac)+(.203 if running else .067)*sin(tau*frac)
                pitch = ((.684 if running else .317)*(1-frac)
                         +(.89 if running else .36)*flight*cos(frac*pi))
                ankle = .176+.136*max(0,pitch)+flight*(.412 if running else .121)*(1.25-frac)
            if fit_soles:
                clearance, roll = roll_sole(foot, pitch, 0 if u < contact else frac)
                lift = 0 if u < contact else flight*(.412 if running else .121)*(1.25-frac)
                ankle = clearance + lift
                y -= roll
            dz = hip-ankle
            length = min(.8799,hypot(dz,y))
            knee = 2*acos(length/.88)
            hip_angle = atan2(y,dz)-knee/2
            thigh.key(f,rot=(hip_angle,0,0))
            shin.key(f,rot=(knee,0,0))
            foot.key(f,rot=(pitch-hip_angle-knee,0,0))


def drummer(base,at,scale,cloth,look,yaw,phase):
    p = Player(base,at,scale,cloth,look,yaw)
    p.root.obj.location.z = 1.056
    for side in (-1,1):
        p.top.line([(side*.224,-.169,.72),(side*.168,-.303,.497),(side*.326,-.454,.139)],.031,LEATHER)
    p.top.cylinder((0,-.562,-.003),.386,.423,cloth,n=24)
    p.top.cylinder((0,-.562,.204),.391,.038,IVORY,n=24)
    for z in (-.212,.188):
        p.top.cylinder((0,-.562,z),.4,.064,GOLD,n=24)
    for i in range(16):
        a,b = tau*i/16,tau*(i+1)/16
        sign = (-1)**i
        p.top.stick((.391*cos(a),-.562+.391*sin(a),.177*sign),
                    (.391*cos(b),-.562+.391*sin(b),-.177*sign),.014,IVORY,7)
    for side,(a,b) in zip((-1,1),p.arms):
        tip = (-side*.353,.038,-.588)
        b.stick((side*.118,-.02,-.331),tip,.025,BROWN)
        b.oval(tip,.046,SUN,n=12)
    for frame,t in frames(1):
        beat = t*6+phase
        p.top.key(frame,rot=(.026*cos(beat*2),.052*cos(beat),.065*sin(beat)))
        p.head.key(frame,rot=(-.215+.091*cos(beat*2),.096*sin(beat),.157*sin(beat*.5)))
        for side,(a,b) in zip((-1,1),p.arms):
            raise_stick = .5+.5*side*cos(beat)
            a.key(frame,rot=(-.552-.172*raise_stick,-side*.079,0))
            b.key(frame,rot=(-1.159-.845*raise_stick,0,0))
    return p


def noble(base,at,scale,cloth,look,yaw):
    p = Player(base,at,scale,cloth,look,yaw,hat=False)
    p.root.turn((0,0,0),[(-1.046,.587,.478),(-.965,.602,.496),(-.485,.491,.422),(-.006,.348,.278)],
                cloth,50,pleat=.066)
    if look == 2:
        for i,v in enumerate(p.root.points):
            if v.y > 0 or abs(v.x) > -v.y*.61:
                p.root.colors[i] = paint('F9B242')
    p.root.turn((0,0,0),[(-.971,.615,.499),(-.916,.608,.495)],GOLD,50,pleat=.066)
    for j in range(5):
        p.root.oval((0,-.334-.05*j,-.145-j*.169),.042,SUN,n=10)
    if look == 2:
        # Gold overdress, dark blue edging and a padded headdress.
        for side in (-1,1):
            p.root.line([(.146*side,-.281,-.06),(.273*side,-.39,-.52),(.437*side,-.367,-.937)],.059,'274B8D')
            for j in range(4):
                p.head.oval((side*.55,.08,-.036-.118*j),(.122,.208,.18),'9C4521')
        p.head.oval((0,.259,.26),(.742,.52,.561),cloth,n=24)
        p.head.oval((0,.351,.255),(.768,.47,.588),'274B8D',n=24)
        for i in range(19):
            u = i*pi/18
            p.head.oval((.686*cos(u),-.108,.227+.479*sin(u)),.048,GOLD,n=10)
    else:
        p.head.turn((0,0,0),[(.39,.675,.628),(.478,.718,.644),(.651,.816,.688),
                               (.751,.535,.447),(.791,.196,.146)],cloth,28)
        p.head.line([(-.463,-.524,.638),(-.29,-.61,.443),(0,-.674,.707),
                     (.29,-.61,.443),(.463,-.524,.638)],.024,GOLD)
        p.head.oval((0,-.653,.572),(.077,.047,.077),IVORY)
        for j in (-1,1):
            p.head.oval((j*.097,-.527,-.245),(.124,.041,.045),'623A24',rot=(0,j*.212,0))
    p.greet()
    # The pair hold their inside arms low, leaving the space between faces clear.
    for f,t in frames(3):
        for side,(a,b) in zip((-1,1),p.arms):
            a.key(f,rot=(-.17+.12*cos(t*2),-side*.26,0))
            b.key(f,rot=(-.856-.157*sin(3*t),side*.37,0))
    return p
