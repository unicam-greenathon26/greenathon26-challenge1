"""Shoot Pip's trip over Camerino on location in five Blender miniatures."""
import argparse
from math import pi
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))

from actors import RED, BLUE, GREEN
from aerial import daylight, dolly, ridges, bounce, countryside
from cinema import render_frames
from cloudbank import cloudbank
from films import FLIGHT, street_beats
from flight_path import fly, glider, CURB
from model import reset, Part, finish
from performance import noble, drummer
from piazza import san_venanzio, orange, lantern, bench, bouquet
from scenery import garland
from silk import street_banner
from village import Street, compass, paving, porcelain
from workshop import dress_flight


def departure(scene):
    pip = glider(scene,.484*.74,38)
    fly(pip,[
        (39,.538,-15.58,1.34,-2,2,1),
        (46,1.057,-15.83,1.977,-8,12,40),
        (55,1.754,-15.83,2.658,-5,18,98),
        (65,2.29,-15.34,3.376,-7,14,144),
        (85,2.628,-13.492,4.384,-5,7,187),
        (106,1.607,-10.845,5.336,-3,14,211),
        (126,-.08,-7.988,6.712,-9,-9,197),
        (145,-.397,-5.411,8.85,-14,-13,163),
    ])
    dolly(scene,'From the satchel',75,4.7,[
        (1,1.014,-18.747,1.61,.425,-15.51,1.55,-.181,0),
        (25,.939,-18.485,1.717,.466,-15.51,1.54,-.205,0),
        (37,.919,-18.564,1.802,.532,-15.546,1.604,-.093,.5),
        (46,1.151,-18.984,2.023,1.127,-15.87,2.167,-.181,2),
        (54,1.676,-19.58,2.392,1.831,-15.796,2.832,-.062,4.2),
    ])
    dolly(scene,'Up to the rose window',[(55,19),(79,20.5),(145,35)],4.75,[
        (55,2.38,-18.663,2.537,1.399,-15.464,3.661,-.29,3.2),
        (74,2.847,-17.94,3.573,1.87,-14.659,4.898,-.17,1.6),
        (99,1.322,-15.731,5.059,1.628,-11.453,6.115,0,-4),
        (124,-1.519,-12.753,6.71,.314,-8.179,7.284,0,-5),
        (145,-2.059,-9.084,8.764,.121,-5.223,9.039,-.36,1.4),
    ])
    daylight(scene,32,144,5.26,'FFDAA6',.091)
    ridges()
    cloudbank(scene,-.14,low=True,high=True)
    st = Street(556)
    st.hillside()
    paving()
    compass((0,-13),5.41,step=CURB)
    san_venanzio(Part('San Venanzio'))
    flags = Part('Festa')
    for s in (-1,1):
        st.flank(s,14,-27,[(3,2,0),(3,2,0),(4,3,3),(3,2,1.3),(3,3,1)])
        st.avenue(s*11,-23,6,5)
        for y in (-7.15,-17.29):
            st.instance(lantern,(s*8.46,y,0))
            st.instance(orange,(s*6.86,y-1.42,0),s*.26,.91)
        st.instance(bench,(s*10.266,-10.971,0),-s*1.53)
        st.instance(bouquet,(s*9.944,-9.37,0))
        for i in range(3):
            y = -6.31-i*4.4
            street_banner((i+s)%3,s*5.856,y,-s*.937,1.13)
            spot = (s*4.74,y-.994,CURB if i==1 else 0)
            drummer(None,spot,.605,(RED,GREEN,BLUE)[i],(2*i+s)%4,-s*1.18,.36*i,
                    beats=street_beats('departure'))
        noble(None,(s*2.295,-5.693,0),.68,'812E3F' if s>0 else BLUE,1 if s>0 else 2,-s*.21)
    for x1,x2 in [(-14,-7.89),(7.89,14)]:
        garland(flags,(x1,-3.552,7.29),(x2,-3.552,7.29),10,.78)


def courtyard(scene):
    from landmarks import gallery, STONE, ROOF
    pip = glider(scene,.476)
    fly(pip,[
        (1,-.923,-11.646,3.239,1,-9,162),
        (22,-.147,-8.213,3.731,-2,-2,176),
        (36,.05,-6.034,3.685,4,9,183),
        (61,-.35,-2.628,2.525,7,9,199),
        (78,-1.27,-1.075,2.114,-1,18,221),
        (94,-2.941,-.266,2.186,-7,11,245),
        (114,-5.356,.155,2.641,-6,5,264),
        (130,-7.367,.132,3.113,-3,-9,275),
        (145,-9.596,-.022,3.337,4,-6,270),
    ])
    dolly(scene,'Beneath the arcade',24,5.4,[
        (1,-1.04,-15.483,2.867,-.394,-11.326,3.713,0,-3),
        (28,-.056,-11.074,3.398,-.21,-7.341,3.902,0,1.3),
        (55,.243,-7.192,3.098,-.499,-3.246,3.62,0,3),
        (71,.202,-5.042,2.63,-1.184,-1.433,3.26,0,3.4),
        (91,-.165,-3.123,2.196,-2.961,-.534,2.736,0,-1),
    ])
    dolly(scene,'Off to the left',[(92,48),(145,56)],4.85,[
        (92,-7.769,1.983,2.401,-2.86,-.391,2.746,-.38,1.86),
        (113,-9.832,.63,2.75,-5.315,.17,3.015,-.389,4),
        (132,-11.524,.13,3.392,-7.772,.129,3.554,-.361,.5),
        (145,-12.982,-.118,3.781,-9.623,-.076,3.726,-.358,-2),
    ])
    daylight(scene,59,114,4.87,'FFE6BB',.093)
    bounce('Loggia',(-12.987,-.28,4.545),(-6,0,2.3),3.34,158)
    bounce('Entry',(-.216,-7.95,4.896),(-.694,-1.214,2.622),3.21,55)
    bounce('Court',(-4.572,-2.253,6.901),(-4.621,-.218,2.36),4.7,218)
    st = Street(386)
    st.house(-20,-8,5,3,pi/2)
    st.house(-20,8.3,5,2,pi/2,eaves=(0,.37))
    st.house(0,-21,5,2,pi)
    for i in (-1,1):
        st.instance(orange,(-16,2.1*i,0),i,1.2)
        st.instance(orange,(i*2.5,-18.96,0),i,1.11)
    paving()
    compass((0,0),3.939)
    court = Part('Cortile',at=(0,0,-.116),scale=4)
    for s in (-1,1):
        gallery(court,5,(0,s*1.56,0),0 if s>0 else pi,open_back=s<0)
        gallery(court,3,(s*2.6,0,0),-s*pi/2,open_back=s<0)
        for t in (-1,1):
            court.box((s*2.93,t*1.898,1.56),(.735,.724,3),STONE,.044)
            court.box((s*2.91,t*1.87,3.073),(.852,.821,.136),ROOF,.042)
            st.instance(orange,(s*8.227,t*4.246,0),s*t,.91)
            st.instance(bouquet,(s*7.479,t*3.569,0),-s*t,.82)
        st.instance(bench,(s*4.126,4.653,0))
        st.instance(orange,(s*6.817,-6.06,.418),0,.562)
        st.instance(lantern,(s*5.869,4.824,0),0,.746)
        noble(None,(s*4.122,-3.473,0),.63,'832349' if s>0 else BLUE,1 if s>0 else 2,-s*2.27)
        noble(None,(s*5.346,2.58,0),.59,'225C75' if s>0 else '602148',2 if s>0 else 0,-s*.81)
    street_banner(1,1.631,5.01,-.158,1.091)
    street_banner(0,-1.631,5.01,.158,1.091)
    street_banner(2,9.146,-.153,-pi/2,1.138)


def rooftops(scene):
    from duomo import portico, tower, piccione, CREAM, ROSE
    from scenery import roof
    from gardens import spire
    pip = glider(scene,.534)
    fly(pip,[
        (0,-7.68,-38.7,14.284,-8,-14,152),
        (18,-5.514,-33.132,16.599,-11,6,165),
        (40,-3.933,-26.39,19.74,-6,8,165),
        (65,-1.34,-18.54,21.69,3,-4,159),
        (91,2.088,-10.045,19.372,9,14,165),
        (110,3.349,-3.836,17.356,0,17,185),
        (132,1.08,3.084,18.783,-8,3,200),
        (145,-.321,7.44,20.86,-7,-13,189),
    ])
    dolly(scene,'Across the tiled roofs',[(1,29),(60,23),(104,24),(145,27)],6.13,[
        (1,-10.819,-43.719,14.76,-8.224,-38.039,15.328,0,-6.5),
        (22,-6.987,-37.077,17.894,-5.216,-31.382,17.685,0,1.788),
        (42,-4.983,-30.969,22.276,-3.281,-25.155,20.899,0,3.51),
        (66,-2.899,-23.661,24.644,-1.061,-17.751,22.417,-.242,-1),
        (90,1.303,-16.001,22.366,2.148,-10.175,20.118,0,-6.5),
        (113,4.212,-8.176,18.711,2.628,-2.647,18.115,0,5),
        (133,3.028,-1.761,19.287,.63,3.782,19.968,0,6),
        (145,1.247,2.412,20.473,-.175,7.88,21.548,0,.7),
    ])
    daylight(scene,43,225,4.824,'FFE7BD',.086)
    countryside()
    cloudbank(scene,-.068)
    st = Street(809)
    st.hillside(rear=36,sides=29)
    paving((0,-7),(53,92))
    compass((0,-2.2),5.804)
    p = Part('Duomo',at=(0,14,.034),scale=5.1)
    portico(p)
    p.box((0,2.649,1.084),(3.59,1.89,2.25),ROSE,.025)
    p.box((0,2.614,2.091),(3.706,2.01,.133),CREAM,.013)
    roof(p,0,2.609,2.197,3.698,1.993,.488)
    for s in (-1,1):
        tower(p,s,concert=True)
        st.flank(s,18,-34,[(3,3,0),(4,2,4.1),(3,3,0),(3,2,3.83),(4,3,0)])
        for k in range(3):
            st.instance(spire,(s*(13.582+.4*k),13+k*4,0),s*k,1.228+.127*k)
        st.avenue(s*15.25,-15,5,6.06,1.226)
        for k in range(3):
            y = -11+k*9.39
            street_banner(k,s*9.84,y,-s*.91,1.52)
            st.instance(lantern,(s*11.792,y-.78,0),0,1.121)
        st.instance(bench,(s*12.69,1.975,0),-s*1.57)
        st.instance(orange,(s*12.63,-.663,0),s,1.36)
        st.instance(orange,(s*12.63,-7.55,0),s,1.29)
    crumbs = Part('Piccioni',at=(0,0,-.08))
    piccione(crumbs,-1.261,5.2,.37,1.3,1.4)
    piccione(crumbs,.124,4.81,-2.19,1.21,.196)
    # Offset the two tallest chimneys so both clocks are visible on the climb.
    for y,levels,offset in [(-42,(2,2,3),None),(-31,(3,2,2),-.187),(-19.89,(2,3,2),-.392)]:
        for j,h in enumerate(levels):
            left = .37 if not j or h>levels[j-1] else 0
            right = .37 if j==2 or h>levels[j+1] else 0
            st.house((j-1)*9.78,y,3,h,eaves=(left,right),chimney=offset if h==3 else None)


def race(scene):
    from landmarks import sanctuary
    from confetti import burst
    from race_day import course, audience, LINE
    pip = glider(scene,.429)
    fly(pip,[
        (0,-3.3,-21.207,10.69,11,-8,163),
        (20,-1.803,-16.283,9.744,13,-13,155),
        (42,.889,-11.39,7.208,17,-22,129),
        (56,2.771,-9.821,5.339,19,-28,76),
        (68,3.467,-9.921,3.994,11,-24,24),
        (82,2.426,-12.1,3.005,6,-14,-27),
        (102,.146,-16.109,2.721,-1,9,-21),
        (120,-.807,-19.889,2.639,-4,7,-4),
        (145,-.537,-24.29,3.268,-8,14,24),
    ])
    dolly(scene,'Wheel towards the race',[(1,19.5),(40,22),(62,25)],5.1,[
        (1,-5.987,-26.692,12.737,-3.589,-20.765,11.954,0,-6),
        (20,-3.665,-21.838,11.934,-1.814,-16.091,10.48,0,-2),
        (42,-.364,-16.22,10.359,.643,-11.265,7.292,-.247,8),
        (55,1.203,-13.698,8.981,1.473,-10.117,5.622,-.068,9.2),
        (62,1.977,-12.093,8.393,2.079,-9.562,4.817,-.085,6.4),
    ])
    dolly(scene,'Alongside the runners',[(63,24),(91,27),(112,31),(145,26)],6.4,[
        (63,2.539,-19.126,3.073,.821,-11.681,2.478,-.45,-2.668),
        (87,1.19,-21.009,2.634,.271,-14.351,1.668,-.35,-1.76),
        (113,-1.476,-24.339,2.127,-.35,-18.302,1.607,-.29,1.84),
        (145,-2.671,-29.754,1.524,.091,-22.295,2.462,-.945,3.14),
    ])
    daylight(scene,29,149,5.229,'FFD39B',.118)
    countryside()
    cloudbank(scene,-.068,low=True)
    st = Street(858)
    st.hillside()
    paving()
    sanctuary(Part('Santa Maria in Via',scale=4.25))
    course()
    audience()
    burst(LINE)
    for side in (-1,1):
        st.flank(side,12.391,-31,[(4,2,0),(3,3,0),(3,2,0),(3,3,1.34),(4,2,0)])
        st.avenue(side*10,-22,6,5.113)
        for k in range(5):
            y = -5.36-4.107*k
            street_banner((k+side)%3,side*5.782,y,-side*.816,1.233)
            st.instance(orange,(side*8.637,y-1.024,0),k,1.079)
            st.instance(bouquet,(side*7.464,y-1.85,0),k,1.113)
    garland(Part('Festoon'),(-12.41,-5.023,8.021),(12.41,-5.023,8.021),42,.991)


def landing(scene):
    from aerial import sunset
    from last_light import BOOK, COVER, afterglow, garden
    pip = glider(scene,.446,touchdown=117)
    fly(pip,[
        (0,-4.58,-24.94,9.792,13,7,179),
        (22,-4.733,-17.671,6.804,17,-12,172),
        (42,-2.588,-11.758,5.709,9,-18,137),
        (58,.779,-9.084,5.235,6,-29,103),
        (72,3.717,-8.789,4.474,14,-23,54),
        (84,5.228,-9.857,3.501,15,-18,12),
        (97,5.593,-11.936,2.426,5,-4,-1),
        (108,5.497,-13.513,1.825,-15,6,-8),
        (115,5.416,-14.079,1.439,-6,1,1),
        (117,*BOOK[:2],COVER,0,0,0),
        (119,*BOOK[:2],COVER,0,0,0),
        (145,*BOOK[:2],COVER,0,0,0),
    ])
    dolly(scene,'The garden fountain',[(1,20),(35,22),(73,29)],6.491,[
        (1,-4.084,-30.391,8.623,-3.39,-24.691,9.401,-.228,-3.79),
        (11,-4.282,-27.087,8.81,-3.497,-21.485,8.519,-.184,-2.62),
        (22,-4.216,-23.279,8.358,-3.451,-17.756,7.034,-.22,-1.42),
        (32,-4.121,-20.127,7.232,-2.631,-14.876,6.073,-.123,.43),
        (46,-3.692,-15.483,6.354,-1.52,-10.851,5.631,-.021,3.719),
        (60,-1.832,-12.148,5.421,1.601,-8.728,4.87,-.08,8.626),
        (73,1.586,-11.336,5.776,4.18,-8.682,4.581,0,5.137),
    ])
    dolly(scene,'The blue book',[(74,55),(105,66),(145,81)],3.7,[
        (74,4.568,-16.78,3.966,4.039,-8.768,4.584,-.426,-4.426),
        (85,5.357,-17.015,3.261,5.036,-9.984,3.734,-.423,-2.76),
        (99,6.113,-17.334,2.77,5.549,-12.265,2.577,-.378,.641),
        (114,6.552,-17.883,2.29,5.371,-14.116,1.794,-.205,1.626),
        (121,6.668,-17.711,2.128,5.391,-14.137,1.679,-.176,.477),
        (145,6.827,-17.598,1.914,5.463,-14.11,1.674,-.229,0),
    ])
    sunset(scene)
    bounce('Warm return',(4.136,-17.82,4.52),(5.4,-12,1.128),3.16,193)
    bounce('Rim',(8.3,-9.762,6.977),(4.426,-14.056,1.41),5.867,354,'FFB055')
    bounce('Sandstone',(-5.116,-8.62,13.3),(0,8,7.953),18,1320,'FFCC94')
    pool = bounce('Pool',(-.712,-13.389,7.427),(-1.026,-6.526,1.619),4.2,154,'FFE4B7')
    pool.data.shape = 'RECTANGLE'
    pool.data.size_y = 1.6
    bounce('Canopy',(-10.62,-22.11,13.432),(-4.34,-15.58,7.956),9.2,1077,'FFC99A')
    countryside()
    cloudbank(scene,-.226,low=True,sunset=True)
    garden()
    afterglow(scene,pool)


SHOTS = {
    'departure': departure,
    'courtyard': courtyard,
    'rooftops': rooftops,
    'race': race,
    'landing': landing,
}


def shoot(name,args):
    scene = reset(4)
    SHOTS[name](scene)
    finish(0)
    porcelain(scene)
    if name in ('race','departure','courtyard'):
        from race_day import sole_edges
        sole_edges()
    if name == 'landing':
        from last_light import glaze
        glaze()
    dress_flight(scene)
    scene.render.engine = 'CYCLES'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    render_frames(scene,name,args,FLIGHT.shots)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('scenes',nargs='*')
    parser.add_argument('--out',type=Path,default=HERE/'renders'/FLIGHT.footage)
    parser.add_argument('--frames',type=int,nargs='+')
    parser.add_argument('--metal',action='store_true')
    parser.add_argument('--width',type=int,default=1920)
    parser.add_argument('--samples',type=int,default=80)
    parser.add_argument('--replace',action='store_true')
    parser.add_argument('--save',action='store_true')
    parser.add_argument('--projects-only',action='store_true',
                        help='Save the editable scenes without rendering the frames')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    for chapter in args.scenes or SHOTS:
        if chapter not in SHOTS:
            parser.error('Unknown scene '+chapter)
        shoot(chapter,args)
