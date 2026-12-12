"""One continuous skinned sheet with a chain of editable Blender bones."""
import bpy
from mathutils import Vector

from model import Part


class Sheet(Part):
    def __init__(self, name, parent, at, span, count):
        super().__init__(name,parent)
        data = bpy.data.armatures.new(name+' folds')
        rig = self.rig = bpy.data.objects.new(data.name,data)
        bpy.context.collection.objects.link(rig)
        rig.parent = parent.obj
        rig.location = at
        data.display_type = 'BBONE'
        self.obj.parent = rig
        skin = self.obj.modifiers.new('Bend','ARMATURE')
        skin.object = rig

        step = Vector(span)/count
        self.unit = step/step.length_squared
        view = bpy.context.view_layer.objects
        active,view.active = view.active,rig
        bpy.ops.object.mode_set(mode='EDIT')
        prior = None
        for i in range(count):
            bone = data.edit_bones.new(f'{rig.name} {i+1:02}')
            bone.head,bone.tail = step*i,step*(i+1)
            if prior:
                bone.parent = prior
                bone.use_connect = True
            prior = bone
        bpy.ops.object.mode_set(mode='OBJECT')
        view.active = active
        self.bones = list(rig.pose.bones)
        self.rest = self.bones[0].bone.matrix_local.to_quaternion()

    def build(self):
        super().build()
        # The influence of each bone peaks at its centre. Blend through
        # every joint, including pieces of thread on either face of a fold.
        groups = [self.obj.vertex_groups.new(name=bone.name) for bone in self.bones]
        for k,point in enumerate(self.points):
            u = max(0,min(len(groups)-1,point.dot(self.unit)-.5))
            left = int(u)
            w = u-left
            groups[left].add([k],1-w,'REPLACE')
            if w:
                groups[left+1].add([k],w,'REPLACE')

    def bend(self, frame, directions):
        """Specify the absolute orientation of each section in sheet space."""
        previous = None
        for bone,target in zip(self.bones,directions,strict=True):
            delta = previous.rotation_difference(target) if previous else target
            q = self.rest.inverted() @ delta @ self.rest
            q.make_compatible(bone.rotation_quaternion)
            bone.rotation_quaternion = q
            bone.keyframe_insert(data_path='rotation_quaternion',frame=frame)
            previous = target
