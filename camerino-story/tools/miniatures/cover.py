"""Light a portrait of Pip on the existing rooftop set, leaving the shot intact."""
from math import pi, radians
from pathlib import Path
import sys

import bpy
from mathutils import Euler, Quaternion, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))

from aerial import bounce
from cinema import device


def pose(scene):
    # Hold the view on the two clocks. Take Pip from the start of an upstroke.
    scene.frame_set(30)
    camera = scene.camera
    lens = camera.data
    root = scene.objects['Perch']
    camera.animation_data_clear()
    lens.animation_data_clear()
    root.animation_data_clear()
    scene.frame_set(17)

    # Pitch and bank in the plane of the photograph. Put the eyes in focus.
    depth = 1.377
    width = depth * lens.sensor_width / lens.lens
    lens.shift_x, lens.shift_y = .123,.008
    lens.dof.aperture_fstop = 2.1
    lens.dof.focus_distance = depth-.195
    bank = Euler(tuple(map(radians,(-7,-19,1)))).to_quaternion()
    root.rotation_mode = 'QUATERNION'
    root.rotation_quaternion = camera.rotation_quaternion @ Quaternion((1,0,0),-pi/2) @ bank
    bpy.context.view_layer.update()
    offset = scene.objects['Owl gaze'].matrix_world.translation - root.location
    target = Vector((width*(.108+lens.shift_x),width*(.028+lens.shift_y),-depth))
    root.location = camera.matrix_world @ target - offset

    def light(name,position,size,power,tint):
        world = camera.matrix_world
        bounce(name,world @ Vector(position),world @ target,size,power,tint)

    light('Sun on the feathers',(.65,1.05,-2.61),.75,81,'FFD68D')
    light('Eye light',(-.85,.26,-.32),.72,24,'FFF0DE')


if __name__ == '__main__':
    folder = HERE/'renders'
    bpy.ops.wm.open_mainfile(filepath=str(folder/'flight/rooftops.blend'),load_ui=False)
    scene = bpy.context.scene
    pose(scene)
    scene.cycles.device = 'CPU'
    device(scene,'--metal' in sys.argv)
    scene.render.use_motion_blur = False
    scene.render.resolution_x, scene.render.resolution_y = 1920,1080
    scene.render.resolution_percentage = 100
    scene.cycles.samples = 96
    scene.cycles.adaptive_threshold = .012
    scene.render.filepath = str(folder/'flight-cover.png')
    bpy.ops.render.render(write_still=True)
