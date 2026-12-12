"""Camera blocking for the short film. One Blender timeline per chapter."""
from math import cos, sin, radians
from mathutils import Vector
import bpy

# Each camera move has a start and end framing. All coordinates in metres.
# Frame width, centre, yaw, elevation, focus offset from centre, roll.
SHOTS = {
    'camerino': [
        (66, 58, .78, (2.64,(-.564,-1.53,2.699),6,6,-.381,-2),
                     (3.096,(-.514,-1.48,2.614),22,5,-.372,0)),
        (144, 46, .74,(6.167,(.39,-1.23,2.42),-11,6,-.39,0),
                     (12.86,(0,0,1.73),12,12,-1.25,0))],
    'vigilia': [
        (52, 48, 1.01, (3.41,(-1.715,-1.06,1.152),37,10,-.18,-4),
                      (3.893,(-1.75,-1.08,2.236),26,5,-.172,-1)),
        (144, 41, 1.02,(9.816,(0,-.874,2.104),-16,6.1,-.381,0),
                      (11.923,(0,-.47,2.067),8,11,-.91,0))],
    'corteo': [
        (68, 61, .89, (3.92,(2.093,-1.215,1.948),-6,9,-.375,-2),
                     (4.832,(.253,-.593,2.049),10,4,-.342,0)),
        (144, 50, 1.15, (9.606,(0,-.291,1.634),14,13,-.94,0),
                       (7.034,(0,-.69,1.708),-7,7,-.513,0))],
    'corsa': [
        (44, 37, .88, (3.202,(-1.008,-.791,.758),-27,3,-.129,-6),
                     (3.776,(.736,-.931,1.071),-9,1,-.078,-3)),
        (144, 37, 1.31, (7.16,(.131,-.695,1.96),18,2,-.372,4),
                       (5.718,(-.008,-.843,2.327),-8,6,-.334,-2))],
    'spada': [
        (66, 45, 1.1, (10.51,(0,-.525,2.49),-41,9,-.85,0),
                      (9.461,(0,-.786,2.578),3,6,-.55,0)),
        (144, 50, .79, (5.53,(.138,-1.295,3.328),15,-2,-.274,3),
                      (4.98,(-.055,-1.164,3.578),-13,2,-.418,-3))],
    'archivio': [
        (57, 55, .81, (5.021,(0,-1.526,1.061),-23,36,-.091,-4),
                      (4.883,(0,-1.466,1.114),-8,28,.083,0)),
        (144, 58, .77, (6.15,(0,-.284,2.704),14,8,-.52,0),
                      (3.565,(0,-.562,2.591),-11,6,-.343,0))],
}


def direct(scene, chapter):
    """Key a moving physical camera with smooth starts and exits at each cut."""
    scene.timeline_markers.clear()
    frame = 1
    for i, (last, lens, aperture, a, b) in enumerate(SHOTS[chapter]):
        title = f'{chapter} {i+1}'
        camera = bpy.data.objects.new(title, bpy.data.cameras.new(title))
        scene.collection.objects.link(camera)
        camera.data.lens = lens
        camera.data.dof.use_dof = True
        camera.data.dof.aperture_fstop = aperture
        camera.data.dof.aperture_blades = 8
        camera.data.clip_end = 200
        scene.timeline_markers.new(title,frame=frame).camera = camera
        if not i:
            scene.camera = camera
        # Continue past each cut to keep motion blur consistent at the edit.
        for f in range(frame-1,last+2):
            t = (f-frame)/(last-frame)
            t = .38*t + .62*t*t*(3-2*t)
            blend = lambda u,v: u+(v-u)*t
            centre = Vector(a[1]).lerp(Vector(b[1]), t)
            yaw, angle = radians(blend(a[2],b[2])), radians(blend(a[3],b[3]))
            direction = Vector((sin(yaw)*cos(angle),-cos(yaw)*cos(angle),sin(angle)))
            distance = blend(a[0],b[0])*lens/36
            camera.location = centre + distance*direction
            camera.rotation_euler = (-direction).to_track_quat('-Z','Y').to_euler()
            camera.rotation_euler.rotate_axis('Z',radians(blend(a[5],b[5])))
            camera.data.dof.focus_distance = distance+blend(a[4],b[4])
            camera.keyframe_insert(data_path='location',frame=f)
            camera.keyframe_insert(data_path='rotation_euler',frame=f)
            camera.data.dof.keyframe_insert(data_path='focus_distance',frame=f)
        frame = last+1
    scene.frame_start = 1
    scene.frame_end = frame-1
    scene.frame_set(1)
