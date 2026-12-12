"""Camera tracks, atmosphere and sunlight for Pip's flight through town."""
from math import cos, sin, radians
from random import Random

import bpy
from mathutils import Quaternion, Vector

from model import Part, paint

DURATION = 144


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
