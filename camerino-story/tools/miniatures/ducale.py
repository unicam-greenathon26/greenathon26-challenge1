"""Stage the university side of Piazza Cavour for the street walk.

Artist's impression from the historic square, with a working sightline
through the gate to the inner arcade. The front faces Blender -Y.
"""
from argparse import ArgumentParser
from math import cos, sin, tau, pi
from pathlib import Path
from random import Random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))

from model import Part, X, frames, reset
from landmarks import arc, gallery
from studio import save, export

PALE = 'FFE5BD'
STONE = 'EFCB98'
SHADE = 'B18569'
OCHRE = 'DEA066'
CLAY = 'B85833'
PANE = '375160'
IRON = '323441'
TIMBER = '653C2B'
GOLD = 'EDB85D'
WIDTH = 21.2
GATE = 7.31


def opening(p, x, z, w, h, grille=False):
    """Projecting sandstone mouldings and a deep timber casement."""
    p.box((x,-.026,z),(w+.392,.13,h+.354),SHADE,.028,seg=1)
    p.box((x,-.085,z),(w,.066,h),TIMBER,0)
    for side in (-1,1):
        p.box((x+side*w*.25,-.113,z),(w*.424,.029,h*.934),PANE,0)
        p.box((x+side*w*.25,-.136,z+h*.281),(w*.424,.024,h*.341),'7399A1',0)
        p.box((x+side*(w*.5+.086),-.152,z),(.165,.23,h+.241),STONE,.024,seg=1)
    p.box((x,-.138,z+h*.109),(w,.071,.061),TIMBER,0)
    p.box((x,-.145,z),(.059,.071,h),TIMBER,0)
    for offset,span,thick,colour in [
        (-h/2-.07,.496,.14,PALE),(h/2+.065,.376,.129,STONE),
        (h/2+.163,.475,.073,PALE),
    ]:
        p.box((x,-.137,z+offset),(w+span,.321,thick),colour,.021,seg=1)
    if grille:
        for i in range(-2,3):
            p.box((x+i*w*.17,-.206,z),(.033,.039,h),IRON,0)
        for i in (-1,0,1):
            p.box((x,-.20,z+i*h*.333),(w,.044,.038),IRON,0)


def wing(p):
    """Three storeys on the left. The high state rooms face the square."""
    x0 = -WIDTH/2
    end = GATE - 3.14
    w = end-x0
    cx = x0+w/2
    p.box((cx,2.4,5.697),(w,4.8,11.67),OCHRE,.044,seg=1)
    for i in range(6):
        x = x0+(i+.5)*w/6
        opening(p,x,9.054,1.16,2.017)
        opening(p,x,5.321,.968,1.352)
        if i==4:
            p.box((x,-.061,1.48),(1.72,.23,3.012),TIMBER,.036)
            for s in (-1,1):
                p.box((x+s*.91,-.175,1.45),(.204,.334,3.03),STONE,.026,seg=1)
                for j in range(3):
                    p.box((x+s*.397,-.174,.58+j*.89),(.688,.075,.765),'8F5434',.038,seg=1)
                p.oval((x+s*.144,-.259,1.259),.069,GOLD,n=8)
            p.box((x,-.2,3.016),(2.103,.374,.197),PALE,.029,seg=1)
        else:
            opening(p,x,1.76,1.093,1.719,True)
            p.box((x,-.086,.283),(w/6,.285,.602),SHADE,.017,seg=1)
    for i in range(19):
        for x in (x0+.142,end-.152):
            p.box((x,-.134,.304+i*.579),(.466 if i%2 else .323,.276,.566),STONE,.017,seg=1)
    for z,depth,h,tone in [(7.524,.313,.118,PALE),(10.896,.47,.216,STONE),
                           (11.32,.576,.147,PALE)]:
        p.box((cx,-.087,z),(w+.165,depth,h),tone,.021,seg=1)
    for j in range(36):
        p.box((x0+.18+j*w/36,-.21,11.162),(.178,.32,.201),SHADE,.018,seg=1)
    # A shallow clay roof with raised courses above the eaves.
    p.box((cx,2.173,11.88),(w+.62,5.79,.187),CLAY,.042,rot=(.158,0,0))
    for j in range(52):
        x = x0-.16+j*(w+.32)/51
        p.stick((x,-.675,11.525),(x,4.989,12.432),.113,'D77442',n=7)


def gateway(p):
    """Vaulted opening, projecting masonry joints and timber doors folded back."""
    x = GATE
    spring, r, span = 3.153, 1.475, WIDTH/2-x
    for side in (-1,1):
        cx = x + side*(r+span)/2
        p.box((cx,1.671,spring/2-.06),(span-r,3.349,spring+.124),'E3AB75',.023,seg=1)
        for i in range(7):
            tone = [STONE,'DDB68B','F2D2A9'][i%3]
            p.box((x+side*(r+.26),-.143,(i+.5)*spring/7),
                  (.654 if i%2 else .544,.46,spring/7-.014),tone,.021,seg=1)
        p.box((x+side*(r+.23),-.163,spring),(.803,.53,.19),PALE,.029,seg=1)
        p.box((x+side*(r+.26),-.211,.243),(.773,.47,.544),SHADE,.035)
        # Recessed doors, hinges and two rows of panels inside the passage.
        p.box((x+side*1.419,1.02,1.507),(.15,1.464,2.994),TIMBER,.023)
        for j in range(3):
            p.box((x+side*1.333,1.02,.566+.923*j),(.081,1.217,.807),'8C583A',.032,seg=1)
            p.box((x+side*1.269,1.02,.566+.923*j),(.074,1.012,.588),'714630',.021,seg=1)
        p.oval((x+side*1.207,1.548,1.23),.089,GOLD,n=8)
    opening_edge = arc(x,spring,r,pi,0,26)
    p.cut([(x-span,spring), *opening_edge, (x+span,spring),
           (x+span,10.46), (x-span,10.46)],1.683,3.368,'E7B683')
    for j in range(15):
        a,b = (j+.018)*pi/15, (j+.982)*pi/15
        outer = r + (.87 if j==7 else .615-.104*(j%2))
        shape = [*arc(x,spring,outer,a,b,2),*arc(x,spring,r-.036,b,a,2)]
        p.cut(shape,-.153,.564 if j==7 else .431,[STONE,PALE,'EDC092'][j%3])
    p.box((x,1.23,.035),(3.153,5.144,.125),STONE,.026,seg=1)
    # The balcony spans the carved arch. Give its rail an actual silhouette.
    opening(p,x,7.355,1.236,2.495)
    for z,depth,thick,tone in [(5.816,1.082,.219,STONE),(5.96,1.294,.112,PALE)]:
        p.box((x,-.436,z),(6.094,depth,thick),tone,.052,seg=1)
    for z in [6.127,6.759,6.914]:
        p.stick((x-2.833,-1.019,z),(x+2.833,-1.019,z),.036,IRON,n=7)
        for side in (-1,1):
            p.stick((x+side*2.833,-1.019,z),(x+side*2.833,0,z),.035,IRON,n=7)
    for i in range(-13,14):
        px = x+i*.218
        p.stick((px,-1.019,5.989),(px,-1.019,6.938),.021,IRON,n=6)
        if i%2:
            p.oval((px,-1.019,6.492),.065,GOLD,n=6)
    for side in (-1,1):
        for i in range(1,5):
            p.stick((x+side*2.833,-i*.209,5.989),(x+side*2.833,-i*.209,6.93),.024,IRON,n=6)
        for j in range(4):
            p.box((x+side*(2.5+.14*(j%2)),-.107,3.79+.41*j),(.474,.268,.396),STONE,.022,seg=1)
        p.box((x+side*2.273,-.227,5.54),(.408,.688,.31),SHADE,.041,seg=1)
    p.box((x,1.585,10.475),(6.775,4.18,.235),CLAY,.042)
    for i in range(-11,12):
        p.stick((x+i*.289,-.502,10.559),(x+i*.289,3.611,10.559),.107,'D47D52',n=7)


def corridor(p):
    """Continue the forecourt to a smaller, sunlit cross gallery."""
    x = GATE
    p.box((x-.496,7.86,-.017),(8.553,9.126,.196),'D68B56',.041,seg=1)
    for t in [-.934,.934]:
        p.box((x+t,6.627,.093),(.114,6.618,.034),PALE,.009,seg=1)
    for j in range(10):
        p.box((x,3.737+j*.63,.097),(1.86,.041,.016),STONE,0)
    # This geometry shares the vocabulary of the rotatable model.
    court = Part('Cortile',p,(x-.672,9.652,-.104),scale=2.173)
    gallery(court,3,(0,0,0),0)
    for side in (-1,1):
        cx = x-.672+side*3.431
        p.box((cx,6.513,3.42),(.311,6.57,7.04),'E49B6B',.029,seg=1)
        p.box((cx,6.513,6.933),(.606,6.797,.196),CLAY,.025,seg=1)
        for j in range(3):
            p.box((cx-side*.183,4.192+2.34*j,3.21),(.28,.281,6.55),STONE,.033,seg=1)
    rng = Random(774)
    for sign in (-1,1):
        x1 = x-.616+sign*2.15
        p.turn((x1,6.92,.086),[(0,.314),(.539,.411),(.54,.467),(.664,.466)],CLAY,12)
        p.stick((x1,6.92,.67),(x1,6.92,1.574),.074,TIMBER,8)
        p.oval((x1,6.92,1.87),(.725,.725,.783),'668248',n=12)
        for i in range(8):
            a = rng.random()*tau
            p.oval((x1+.673*cos(a),6.92+.673*sin(a),rng.uniform(1.63,2.19)),.123,'F9942F',n=7)


def rose(p, x, y, z, size, petal, heart):
    for i in range(5):
        a = i*tau/5
        p.oval((x+size*.51*sin(a),y,z+size*.51*cos(a)),
               (size*.34,size*.102,size*.459),petal,(0,a,0),n=8)
    p.oval((x,y-.032,z),(size*.318,.068,size*.318),heart,n=8)


def detailing(p):
    # Limestone dedication and small carved rose bosses along the stringcourse.
    p.box((-1.07,-.143,3.722),(1.084,.283,1.63),SHADE,.045)
    p.box((-1.07,-.272,3.722),(.925,.119,1.503),PALE,.025)
    rose(p,-1.07,-.366,4.083,.253,STONE,SHADE)
    for i, length in enumerate([.66,.541,.603,.434,.535]):
        p.box((-1.07,-.341,3.696-i*.123),(length,.017,.031),SHADE,0)
    for i in range(6):
        x = i*2.452-9.36
        if i%2==0:
            rose(p,x,-.222,7.236,.221,PALE,SHADE)
        else:
            p.cut([(x,6.958),(x+.182,7.119),(x+.182,7.402),
                   (x-.182,7.402),(x-.182,7.119)],-.19,.222,PALE)
            p.box((x,-.306,7.251),(.065,.033,.279),SHADE,0,(0,-.741,0))
    p.cut([(GATE,4.813),(GATE+.392,5.119),(GATE+.392,5.685),
           (GATE-.392,5.685),(GATE-.392,5.119)],-.354,.334,STONE)
    rose(p,GATE,-.574,5.349,.313,PALE,GOLD)
    # The small return links the recessed front to the older mapped wing.
    p.box((-10.398,-3.231,5.619),(.47,6.812,11.541),OCHRE,.038,seg=1)
    p.box((-10.41,-3.182,11.42),(.862,6.885,.159),CLAY,.025,seg=1)
    for j in range(3):
        at = (-10.122,-1.227-j*2.163,0)
        trim = Part('Return window',p,at,(0,0,pi/2))
        opening(trim,0,8.94,1.008,2.033)
        opening(trim,0,5.218,.878,1.23)
        opening(trim,0,1.648,.909,1.786,True)
    p.box((10.496,5.331,4.938),(.298,10.692,10.104),'D59867',.039,seg=1)
    p.box((10.483,5.357,10.066),(.594,10.804,.171),CLAY,.032,seg=1)


def standard(p, side):
    """Linked cloth under the rail. The wave travels toward the weighted tip."""
    x = GATE + side*2.098
    first = (x,-1.093,6.927)
    crimson, linen = 'B82F35', 'FFEDC0'
    cloth, motif = (crimson,linen) if side==1 else (linen,crimson)
    top = Part('Festival rose',p,first)
    for pin in (-.43,0,.43):
        p.stick((x+pin,-1.114,7.006),(x+pin,-1.008,6.866),.049,GOLD,n=7)
    lower = Part('Pleat',top,(0,0,-1.381))
    edge = Part('Damask',lower,(0,0,-.644))
    tip = Part('Weighted tip',edge,(0,0,-.526))
    for j,(part,h) in enumerate([(top,1.391),(lower,.654),(edge,.536)]):
        part.box((0,0,-h/2),(1.155,.044,h),cloth,0)
        for sx in (-1,1):
            part.box((sx*.528,-.026,-h/2),(.045,.018,h),GOLD,0)
            part.box((sx*.451,-.027,-h/2),(.027,.016,h),motif,0)
    rose(top,0,-.094,-.841,.383,motif,GOLD)
    for h in [-.352,-.297,-.149]:
        edge.box((0,-.026,h),(.857,.019,.042),GOLD if h==-.297 else motif,0)
    tip.cut([(-.577,0),(0,-.529),(.577,0)],0,.044,cloth)
    tip.line([(-.536,-.035,-.028),(0,-.035,-.478),(.536,-.035,-.028)],.029,GOLD,6)
    tip.oval((0,0,-.546),.061,GOLD,n=7)
    for f,t in frames(2):
        wave = 3*t+side*.88
        gust = .124*sin(wave)+.074*sin(5*t+side)+.036*sin(7*t)
        top.key(f,rot=(-.267+gust,0,0))
        for i,joint in enumerate((lower,edge,tip)):
            lag = .841*(i+1)
            angle = .152*cos(wave-lag) + .106*sin(5*t+side-1.6*lag)
            joint.key(f,rot=(angle,.036*sin(4*t-lag),.046*cos(wave-lag)))


def court_end(p):
    """Low side street in the set. Leave the main entrance above its eaves."""
    from facades import opening as street_opening
    annex = Part('Side arcade',p,(17.51,2.833,0))
    annex.box((0,3.38,4.441),(14.11,6.795,9.116),'D88D69',.044,seg=1)
    for i in range(-2,3):
        x = i*2.821
        bay = Part('Piazza bay',annex,(x,-.041,0))
        street_opening(bay,i==0)
        for z,h in [(4.73,1.675),(7.305,1.268)]:
            opening(annex,x,z,1.157,h)
    for z,depth,thick,tone in [(3.417,.297,.151,PALE),(8.669,.557,.231,STONE)]:
        annex.box((0,-.076,z),(14.198,depth,thick),tone,.021,seg=1)
    annex.box((0,3.051,9.221),(14.565,7.535,.186),CLAY,.033,rot=(.112,0,0))
    for j in range(45):
        x = -7.102+j*.323
        annex.stick((x,-.65,8.898),(x,6.76,9.717),.127,'CE653C',n=6)
    # A low parapet leaves a view over the valley.
    for j in range(7):
        y = 1.83-j*2.028
        annex.box((6.774,y-.964,.655),(.78,2.076,1.372),'E4B38A',.02,seg=1)
        annex.box((6.751,y-.964,1.41),(.926,2.035,.152),PALE,.029,seg=1)
        annex.box((6.741,y-.036,.912),(.964,.662,1.918),STONE,.034,seg=1)
        annex.box((6.741,y-.036,1.91),(1.028,.727,.139),PALE,.018,seg=1)


def palace():
    p = Part('CorteDucale')
    wing(p)
    gateway(p)
    corridor(p)
    detailing(p)
    court_end(p)
    for side in (-1,1):
        standard(p,side)
    return p


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--glb', type=Path, default=HERE.parents[1]/'frontend/public/game/assets/stage')
    parser.add_argument('--studio', type=Path, default=HERE/'renders')
    parser.add_argument('--preview', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    scene = reset(8)
    building = palace()
    export(scene,'ducale',args.glb,12)
    # Centre the full width in the editable portrait. Keep the web
    # pivot on the original wing for alignment in Piazza Cavour.
    building.obj.location.x = -7.02
    save(scene,'ducale',args.studio,args.preview,width=43,focus=5.54,azimuth=.152,elevation=.411)


if __name__ == '__main__':
    main()
