"""Blender fly-ins from the illustrated ridge to six places in Camerino."""
import argparse
import json
from math import cos, sin, radians
from pathlib import Path
import sys
import time

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from aerial import daylight
from cinema import device
from coppi import clay
from groves import groves
from model import reset, finish
from paving import limestone, paving
from relief_sites import SITES, monuments
from roofs import blocks
from terrain import Ridge, town_data
from visitors import visitors

# The page uses the matching ratios at every width. There is no object-fit
# cropping. Pin centres are computed with the very same Blender camera.
FRAMES = 72
LAYOUT = {
    # width, height, point of interest, bearing, elevation, scale, aperture
    'wide': (1584,720, (-423,-347,143), 40,50,1410,.016),
    'tall': (880,1080, (-382,-356,110), -19,58,1240,.052),
}
CLOSE = {
    # point on the grid, focus above grade, bearing, elevation, scale
    'venanzio': (42,-11,11, -66,36,102),
    'domenico': (-135,24,7, 45,45,138),
    'cavour': (-398,-214,12, -14,33,96),
    'francesco': (-611,-271,10, 26,35,122),
    'santamaria': (-770,-650,11, 87,35,85),
    'rocca': (-798,-752,9, 43,31,86),
}


def compose():
    s = reset(FRAMES*len(SITES)//24)
    s.frame_end -= 1
    town = town_data()
    ridge = Ridge(town)
    s['Map'] = town['credit']
    s['Heights'] = ridge.credit
    ridge.surface()
    piazzas = paving(town, ridge)
    roofs = blocks(town, ridge)
    monuments(ridge)
    visitors(ridge)
    groves(town, ridge)
    finish(0)
    clay(*roofs)
    limestone(piazzas)
    daylight(s, 35, 91, 5.1, 'FFE0AC', .085)
    s.render.engine = 'CYCLES'
    s.render.use_persistent_data = True
    s.render.use_motion_blur = True
    s.render.motion_blur_shutter = .32
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGB'
    s.render.image_settings.compression = 12
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 3
    s.cycles.adaptive_threshold = .028
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium High Contrast'
    return s, ridge


def smooth(t):
    t = min(1., max(0., t))
    return t*t*(3-2*t)


def flyin(s, ridge, layout, site):
    width, height, start, yaw, tilt, size, aperture = LAYOUT[layout]
    s.render.resolution_x = width
    s.render.resolution_y = height
    lens = bpy.data.cameras.new(site)
    lens.type = 'ORTHO'
    lens.clip_end = 3500
    lens.dof.use_dof = True
    lens.dof.aperture_blades = 8
    lens.dof.focus_distance = 1550
    camera = bpy.data.objects.new(site, lens)
    s.collection.objects.link(camera)
    x,y,z, azimuth,elevation,span = CLOSE[site]
    destination = Vector((x, y, ridge.height(x, y)+z))
    if layout == 'tall':
        span *= .733
    first = list(SITES).index(site)*FRAMES+1
    s.timeline_markers.new(site, frame=first).camera = camera
    for i in range(-1,FRAMES+1):
        t = i/(FRAMES-1)
        u = smooth(t)
        scale = size * (span/size)**u
        # The target should move continuously towards the middle of the
        # frame even during the steepest part of the logarithmic zoom.
        centre = destination + (Vector(start)-destination)*((1-u)*scale/size)
        a = radians(yaw + (azimuth-yaw)*smooth((t-.05)/.93))
        b = radians(tilt + (elevation-tilt)*smooth((t-.18)/.82))
        d = Vector((cos(b)*sin(a), -cos(b)*cos(a), sin(b)))
        camera.location = centre + 1550*d
        camera.rotation_euler = (-d).to_track_quat('-Z','Y').to_euler()
        camera.keyframe_insert(data_path='location', frame=first+i)
        camera.keyframe_insert(data_path='rotation_euler', frame=first+i)
        lens.ortho_scale = scale
        lens.keyframe_insert(data_path='ortho_scale', frame=first+i)
        lens.dof.aperture_fstop = aperture*(.235/aperture)**u
        lens.dof.keyframe_insert(data_path='aperture_fstop', frame=first+i)
    return camera


def project(scene, ridge):
    scene.frame_set(1)
    bpy.context.view_layer.update()
    places = {}
    for site, (x,z) in SITES.items():
        p = Vector((x, -z, ridge.height(x, -z)))
        v = world_to_camera_view(scene, scene.camera, p)
        if not (0 < v.x < 1 and 0 < v.y < 1):
            raise ValueError(f'Off-screen site: {site}')
        places[site] = [round(100*v.x,3), round(100*(1-v.y),3)]
    return places
