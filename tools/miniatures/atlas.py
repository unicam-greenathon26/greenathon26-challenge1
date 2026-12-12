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
    'venanzio': (41,-11,9, -64,36,107),
    'domenico': (-135,24,7, 45,45,138),
    'cavour': (-398,-215,10, -14,34,106),
    'francesco': (-611,-271,10, 26,35,122),
    'santamaria': (-769,-650,9, 94,35,89),
    'rocca': (-798,-755,9, 43,35,83),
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
        lens.dof.aperture_fstop = aperture*(.065/aperture)**u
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


def check_path(scene, ridge, site):
    """Check all framing, actual timeline cuts and the final lock on target."""
    x,y,z,*_ = CLOSE[site]
    focus = Vector((x,y,ridge.height(x,y)+z))
    start = list(SITES).index(site)*FRAMES+1
    prev = None
    for frame in range(start, start+FRAMES):
        scene.frame_set(frame)
        cam = scene.camera
        point = world_to_camera_view(scene, cam, focus)
        if cam.name != site or not (.055 < point.x < .945 and .055 < point.y < .945):
            raise ValueError(f'Lost {site} on frame {frame}')
        if prev is not None and (point.xy-prev).length > .025:
            raise ValueError(f'Sudden movement on frame {frame}')
        prev = point.xy
    if (point.xy-Vector((.5,.5))).length > .001:
        raise ValueError(f'Off-centre view of {site}')


def render(scene, frame, target, replace):
    if target.is_file() and not replace:
        return
    target.parent.mkdir(exist_ok=True, parents=True)
    temp = target.with_name('temp-'+target.name)
    scene.frame_set(frame)
    scene.render.filepath = str(temp)
    start = time.monotonic()
    bpy.ops.render.render(write_still=True)
    temp.replace(target)
    print(target.relative_to(target.parents[2]), f'{time.monotonic()-start:.2f}s', flush=True)


def draw(layout, args):
    folder = args.out.resolve()/layout
    folder.mkdir(exist_ok=True, parents=True)
    scene,ridge = compose()
    cameras = [flyin(scene,ridge,layout,site) for site in SITES]
    scene.camera = cameras[0]
    for site in SITES:
        check_path(scene,ridge,site)
    pins = project(scene,ridge)
    (folder/'pins.json').write_text(json.dumps(pins,indent=2)+'\n')
    print(layout, pins, flush=True)
    scene.cycles.samples = args.samples
    scene.render.resolution_percentage = 100
    if args.save:
        from package_sets import studio_view
        scene.render.filepath = '//renders/'+layout+'-'
        studio_view(scene)
        for area in bpy.context.screen.areas:
            if area.type == 'VIEW_3D':
                area.spaces.active.clip_end = 4500
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(folder/f'{layout}.blend'),
                                   relative_remap=False, compress=True)
    device(scene, args.metal)
    scene.render.resolution_percentage = args.percent
    if args.stills:
        render(scene, 1, folder/'town.png', args.replace)
    for i,site in enumerate(SITES):
        if site not in args.sites:
            continue
        if args.stills:
            render(scene,(i+1)*FRAMES,folder/f'{site}.png',args.replace)
        else:
            for frame in args.frames:
                render(scene,i*FRAMES+frame,folder/site/f'{frame:04d}.png',args.replace)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--layout', choices=LAYOUT, nargs='+', default=list(LAYOUT))
    parser.add_argument('--sites', choices=SITES, nargs='+', default=list(SITES))
    parser.add_argument('--out', type=Path, default=HERE/'renders'/'atlas')
    parser.add_argument('--frames', type=int, nargs='+', default=range(1,FRAMES+1))
    parser.add_argument('--samples', type=int, default=32)
    parser.add_argument('--percent', type=int, default=100)
    parser.add_argument('--metal', action='store_true')
    parser.add_argument('--replace', action='store_true')
    parser.add_argument('--save', action='store_true')
    parser.add_argument('--stills', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    if any(not 1 <= f <= FRAMES for f in args.frames):
        parser.error(f'Render only frames 1 to {FRAMES}')
    for layout in args.layout:
        draw(layout, args)
