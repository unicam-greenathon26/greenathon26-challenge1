"""Camera tracks, atmosphere and sunlight for Pip's flight through town."""
from math import cos, sin, radians
from random import Random

import bpy
from mathutils import Quaternion, Vector

from model import Part, paint

from films import SHOT_FRAMES as DURATION


def along(keys, frame):
    """Cubic Hermite path with continuous velocity at unevenly spaced keys."""
    i = 1
    while i < len(keys)-1 and frame > keys[i][0]:
        i += 1
    p, a, b, q = (keys[k] for k in (max(0,i-2),i-1,i,min(i+1,len(keys)-1)))
    span = b[0]-a[0]
    t = (frame-a[0])/span
    result = []
    for j in range(1,len(a)):
        v = (b[j]-p[j])/(b[0]-p[0])*span
        w = (q[j]-a[j])/(q[0]-a[0])*span
        result.append(a[j]+(b[j]-a[j])*t*t*(3-2*t)+t*(1-t)*((1-t)*v-t*w))
    return result


def dolly(scene, name, lens, aperture, keys):
    """Position, point of interest, focus offset and bank angle for each lens."""
    cam = bpy.data.cameras.new(name)
    if isinstance(lens, (int,float)):
        cam.lens = lens
    else:
        for frame,value in lens:
            cam.lens = value
            cam.keyframe_insert(data_path='lens',frame=frame)
    cam.dof.use_dof = True
    cam.dof.aperture_fstop = aperture
    cam.dof.aperture_blades = 8
    cam.clip_end = 1450
    camera = bpy.data.objects.new(name, cam)
    scene.collection.objects.link(camera)
    camera.rotation_mode = 'QUATERNION'
    scene.timeline_markers.new(name, frame=keys[0][0]).camera = camera
    if keys[0][0] == 1:
        scene.camera = camera
    previous = None
    for frame in range(keys[0][0]-1, keys[-1][0]+2):
        x,y,z,u,v,w,offset,roll = along(keys, frame)
        camera.location = x,y,z
        sight = Vector((u-x,v-y,w-z))
        rot = sight.to_track_quat('-Z','Y') @ Quaternion((0,0,1),radians(roll))
        if previous is not None and rot.dot(previous) < 0:
            rot.negate()
        previous = rot
        camera.rotation_quaternion = rot
        cam.dof.focus_distance = max(.1,sight.length+offset)
        camera.keyframe_insert(data_path='location',frame=frame)
        camera.keyframe_insert(data_path='rotation_quaternion',frame=frame)
        cam.dof.keyframe_insert(data_path='focus_distance',frame=frame)


def daylight(scene, elevation, bearing, energy, color, strength=.091):
    """Physical sky behind the skyline. A separate solar disc casts soft shadows."""
    scene.world = world = bpy.data.worlds.new('Over the Sibillini')
    world.use_nodes = True
    nodes = world.node_tree.nodes
    sky = nodes.new('ShaderNodeTexSky')
    sky.sky_type = 'MULTIPLE_SCATTERING'
    sky.sun_disc = False
    sky.sun_elevation = radians(elevation)
    sky.sun_rotation = radians(bearing)
    sky.altitude = 620
    sky.aerosol_density = 1.47
    sky.air_density = 1.04
    sky.location = (-465,256)
    world.node_tree.links.new(sky.outputs[0],nodes['Background'].inputs[0])
    nodes['Background'].inputs[1].default_value = strength
    light = bpy.data.lights.new('Sunlight','SUN')
    light.angle = radians(3.1)
    light.energy = energy
    light.color = paint(color)
    sun = bpy.data.objects.new('Sunlight',light)
    scene.collection.objects.link(sun)
    az,alt = radians(bearing),radians(elevation)
    direction = Vector((-sin(az)*cos(alt),cos(az)*cos(alt),sin(alt)))
    sun.location = 45*direction
    sun.rotation_euler = (-direction).to_track_quat('-Z','Y').to_euler()
    return direction


def ridges():
    """Several bands of rounded, receding relief beyond the roofline."""
    rng = Random(251)
    for i, (distance,height,upper,lower) in enumerate([
        (94,8,'71A36A','658155'), (155,19,'6C9188','89A772'),
        (273,41,'7093AD','98AE9F'), (465,97,'91B1CD','BEC6CE'),
        (684,137,'B7C7DA','D6D1DA'),
    ]):
        ridge = Part('Foothills', finish='Haze')
        count = 246
        samples = []
        for j in range(count):
            angle = (j/(count-1)-.5)*3.91
            fold = .18*sin(9*angle+3.45*i)+.102*cos(15*angle-1.11*i)
            crag = .032*sin(38*angle)+.022*cos(72*angle)+rng.uniform(-.027,.027)
            h = height*(1+fold+crag)
            samples.append((angle,h))
        rows = 9
        for row in range(rows):
            f = row/(rows-1)
            for a,h in samples:
                t = a+.06*sin(2*a)*f+.038*cos(18*a)*f
                d = distance*(1-.39*f+.046*cos(9*a+2*i))
                ridge.points.append(Vector((sin(t)*d,cos(t)*d,h-(height+19)*f**1.5)))
                ridge.colors.append(tuple((a*(1-f)+b*f) for a,b in zip(paint(upper), paint(lower))))
        for j in range(count-1):
            for r in range(rows-1):
                k = j+r*count
                ridge.faces.append((k,k+count,k+count+1,k+1))


def bounce(name, at, aim, size, power, color='FFE6CA'):
    """Soft light from the sunlit paving or a pale wall just outside the frame."""
    source = bpy.data.lights.new(name,'AREA')
    source.shape = 'DISK'
    source.size = size
    source.color = paint(color)
    source.energy = power
    lamp = bpy.data.objects.new(name,source)
    bpy.context.scene.collection.objects.link(lamp)
    lamp.location = at
    lamp.rotation_euler = (Vector(aim)-Vector(at)).to_track_quat('-Z','Y').to_euler()
    return lamp


def countryside():
    """Rounded foothills, a patchwork of orchards, and the distant Apennines."""
    rng = Random(621)
    for k,(distance,altitude,light,dark,trees) in enumerate((
        (109,6,'A5B35B','738754','507B51'),
        (174,14,'93B17A','719562','507D67'),
        (249,22,'81A695','709089','618688'),
        (408,41,'739ABC','879DB7',None),
        (604,84,'9FB9D4','C5CAD8',None),
    )):
        hill = Part('Sibillini' if not trees else 'Fields', finish='Haze')
        count = 252
        rows = 15
        phase = 2.45*k
        for row in range(rows):
            t = row/(rows-1)
            for i in range(count):
                a = (i/(count-1)-.5)*3.58
                v = a-.322*t+.049*cos(28*a+phase)*t
                edge = .27*cos(7*v+phase)+.118*sin(16*v-1.6*phase)+.09*sin(36*v+phase)
                rough = .046*sin(72*v+phase)+rng.uniform(-.031,.031)
                height = altitude*(1+edge+rough)-t**1.49*(altitude+19)
                r = distance*(1-.38*t+.05*cos(10*a+phase))
                hill.points.append(Vector((r*sin(a),r*cos(a),height)))
                green = .48 + .28*cos(20*v+.58*phase) + .25*cos(45*a+phase+5*t)
                if trees:
                    green = round(green*3)/3
                hill.colors.append(tuple(c*green+d*(1-green) for c,d in zip(paint(light),paint(dark))))
                if row and i:
                    n = i+count*row
                    hill.faces.append((n-count-1,n-1,n,n-count))
        if not trees:
            continue
        grove = Part('Woodland', finish='Haze')
        for _ in range(60):
            point = rng.choice(hill.points[:8*count])
            if abs(point.x) > point.y*.88:
                continue
            tall = rng.random() < .34
            for j in range(6):
                size = rng.uniform(.72,1.58)*(1+.31*k)
                x = point.x + (j-2.5)*1.712
                y = point.y + rng.uniform(-1.1,1.1)
                z = point.z-1.12*size
                if tall:
                    grove.turn((x,y,z), [(0,.72*size),(2*size,.964*size),
                               (4.38*size,.34*size),(4.97*size,.044)],trees,6)
                else:
                    grove.oval((x,y,z+.9*size),(2*size,2*size,1.657*size),trees,n=7)


def cirrus():
    """Wind-stretched banks fading into the blue at high altitude."""
    rng = Random(378)
    for x,y,z,scale in (
        (-157,365,126,1.32), (151,327,105,1), (87,424,116,.672),
        (-61,365,98,.714), (17,315,159,.8),
    ):
        cloud = Part('Cloud',at=(x,y,z),scale=scale,finish='Haze')
        cloud.obj.visible_shadow = False
        for j in range(9):
            u = j/4-1
            r = rng.uniform(.72,1.163)*(1.3-.854*abs(u))
            cloud.oval((u*40,rng.uniform(-7,7),r*3.1),
                       (16,8.52*r,6.12*r),'E4E5EA',n=11)
        cloud.key(1,at=(x,y,z))
        cloud.key(145,at=(x+4.72,y,z))


def sunset(scene):
    """Amber sun and rosy sky in camera. Keep the indirect light less saturated."""
    daylight(scene,10.43,7.53,5.61,'FFAA60',.157)
    tree = scene.world.node_tree
    sky = next(n for n in tree.nodes if n.type == 'TEX_SKY')
    sky.sun_rotation = radians(-7.53)
    sky.air_density = 1.24
    sky.aerosol_density = 3.54
    sky.sun_disc = True
    sky.sun_size = radians(3.21)
    sky.sun_intensity = .002
    sky.location = (-724,100)
    rays = tree.nodes.new('ShaderNodeLightPath')
    rays.location = (-746,694)
    tint = tree.nodes.new('ShaderNodeMixRGB')
    tint.location = (-372,256)
    tint.blend_type = 'MULTIPLY'
    tint.inputs[2].default_value = (*paint('FFAC7F'),1)
    tree.links.new(rays.outputs['Is Camera Ray'],tint.inputs[0])
    tree.links.new(sky.outputs[0],tint.inputs[1])
    tree.links.new(tint.outputs[0],tree.nodes['Background'].inputs[0])
