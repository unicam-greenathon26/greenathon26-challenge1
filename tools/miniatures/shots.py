"""Camera blocking for the short film. One Blender timeline per chapter."""
from math import cos, sin, radians
from mathutils import Vector
import bpy

# Each camera move has a start and end framing. All coordinates in metres.
# Frame width, centre, yaw, elevation, focus offset from centre, roll.
SHOTS = {
    'camerino': [
        (60, 53, .78, (2.43,(-.632,-1.53,2.638),-18,9,-.38,-3),
                     (3.53,(-.358,-1.48,2.54),-4,9,-.45,0)),
        (144, 46, .74,(5.14,(.289,-1.23,2.15),-11,6,-.39,0),
                     (9.91,(0,0,1.724),12,16,-1.25,0))],
    'vigilia': [
        (52, 48, 1.01, (3.41,(-1.715,-1.06,1.152),37,10,-.18,-4),
                      (3.63,(-1.75,-1.08,1.903),26,5,-.172,-1)),
        (144, 41, 1.02,(7.26,(0,-.974,1.78),-16,6,-.308,0),
                      (8.64,(0,-.47,1.664),8,12,-.91,0))],
    'corteo': [
        (68, 61, .89, (3.84,(2.093,-1.215,1.455),-6,9,-.375,-2),
                     (4.38,(.396,-.593,1.978),10,4,-.342,0)),
        (144, 50, 1.15, (8.496,(0,-.291,1.615),14,15,-.94,0),
                       (6.636,(0,-.69,1.631),-7,7,-.513,0))],
    'corsa': [
        (44, 37, .88, (3.202,(-1.008,-.791,.758),-27,3,-.129,-6),
                     (3.776,(.736,-.931,1.234),-9,1,-.078,-3)),
        (144, 37, 1.31, (6.657,(.131,-.695,1.898),18,2,-.372,4),
                       (5.346,(-.008,-.843,2.259),-8,6,-.334,-2))],
    'spada': [
        (66, 45, 1.1, (8.517,(0,-.49,2.028),-13,11,-.956,0),
                      (7.503,(0,-.786,2.185),5,6,-.55,0)),
        (144, 50, .79, (4.562,(.138,-1.295,3.151),15,-2,-.274,3),
                      (3.91,(-.055,-1.164,3.186),-13,2,-.418,-3))],
    'archivio': [
        (67, 55, .81, (4.139,(0,-1.463,.982),-26,32,-.091,-4),
                      (4.818,(0,-.926,1.839),-8,24,.083,0)),
        (144, 58, .77, (5.85,(0,-.284,2.584),14,8,-.52,0),
                      (3.638,(0,-.562,2.423),-11,6,-.343,0))],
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
