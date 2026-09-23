"""Bake original AC animation into a lightweight diagnostic mesh cache for BeamNG.
Left contact is corrected with two-segment IK over the original pose during baking.
"""
import bpy
import json
import math
import numpy as np
import sys
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent))
from ac_wheel_reference import wheel_reference
from arm_contact_ik import apply_left

root = Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(root/'experiments/ac_driver/arms_animated.blend'))
scene = bpy.context.scene
rig = bpy.data.objects['hotw_ac_driver']
sample_frames=list(range(38,64))
neutral_index=sample_frames.index(50)
gloves = bpy.data.objects['hotw_ac_gloves']
# Grip centers use the original glove geometry, not the wrist pivot.
left_bones = {'DRIVER:RIG_HAND_L'}
left_bones.update(b.name for b in rig.data.bones['DRIVER:RIG_HAND_L'].children_recursive)
left_groups = {g.index for g in gloves.vertex_groups if g.name in left_bones}
left_vertices = [v.index for v in gloves.data.vertices if sum(g.weight for g in v.groups if g.group in left_groups) > .5]
right_vertices = [v.index for v in gloves.data.vertices if v.index not in left_vertices]
grips = []
for frame in sample_frames:
    scene.frame_set(frame)
    evaluated = gloves.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    grips.append([np.mean([mesh.vertices[i].co[:] for i in ids], axis=0) for ids in [left_vertices,right_vertices]])
    evaluated.to_mesh_clear()
grips = np.asarray(grips)
# Use source wheel geometry. Glove centroids are not rim contacts and are asymmetric.
center,basis,radius,reference=wheel_reference()
right,up,normal=basis[:,0],basis[:,1],basis[:,2]
angles = np.degrees(np.unwrap(np.arctan2((grips[:,1]-center)@up,(grips[:,1]-center)@right)))
angles -= angles[neutral_index]
print('AC_WHEEL_REFERENCE', json.dumps(reference))
scene.frame_set(50)
grip_local=rig.pose.bones['DRIVER:RIG_HAND_L'].matrix.inverted()@Vector(grips[neutral_index,0])

objects = sorted([o for o in scene.objects if o.type=='MESH'],key=lambda o:o.name)
# Reduce only the preview geometry; retain originals in the Blender source.
scene.frame_set(50)
for obj in objects:
    bpy.context.view_layer.objects.active=obj
    modifier = obj.modifiers.new('Preview simplification','DECIMATE')
    modifier.ratio=.35
    # Apply before armature so topology stays constant over the entire clip.
    bpy.ops.object.modifier_move_up(modifier=modifier.name)
    bpy.ops.object.modifier_apply(modifier=modifier.name)

frames=[]
triangles=[]
colors=[]
contact_checks=[]
for frame in sample_frames:
    scene.frame_set(frame)
    angle=math.radians(float(angles[sample_frames.index(frame)]))
    target=center+basis@np.array([-radius*math.cos(angle),-radius*math.sin(angle),0])
    check=apply_left(rig,grip_local,target)
    check.update(frame=frame,angle_deg=math.degrees(angle))
    contact_checks.append(check)
    coords=[]
    for obj in objects:
        evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh=evaluated.to_mesh()
        mesh.calc_loop_triangles()
        offset=len(coords)//3
        vertices=(np.array([v.co[:] for v in mesh.vertices])-center)@basis
        coords.extend(round(float(x),6) for x in vertices.flatten())
        if frame==sample_frames[0]:
            for triangle in mesh.loop_triangles:
                triangles.extend(int(i)+offset+1 for i in triangle.vertices)
                colors.append(0 if 'gloves' in obj.name else 1)
        evaluated.to_mesh_clear()
    frames.append(coords)
assert all(len(f)==len(frames[0]) for f in frames)
assert all(math.isfinite(v) for f in frames for v in f)
# The source grip angle must be monotonic to drive it from the wheel without ambiguity.
order=np.argsort(angles)
assert np.all(np.diff(angles)>0) or np.all(np.diff(angles)<0), 'Non-monotonic grip trajectory: requires a hand-transfer state machine'
cache={'schema':1,'source':'Assetto Corsa bmw_1m steer.ksanim frames 38-63',
       'contact_correction':{'type':'baked two-segment IK','side':'left','checks':contact_checks},
       'wheel_reference':reference,
       'radius_m':radius,'angles_deg':[round(float(angles[i]),6) for i in order],
       'frames':[frames[i] for i in order], 'triangles':triangles,'materials':colors,
       'vertex_count':len(frames[0])//3, 'triangle_count':len(triangles)//3}
destination=root/'mod/hotw/ac_preview.json'
print('LEFT_CONTACT_MAX_ERROR_M',max(c['grip_error_m'] for c in contact_checks))
assert max(c['grip_error_m'] for c in contact_checks if abs(c['angle_deg'])<=45)<.001
destination.write_text(json.dumps(cache,separators=(',',':')),encoding='utf-8')
print('HOTW_BAKE',cache['vertex_count'],cache['triangle_count'],len(frames),'frames',destination.stat().st_size,'bytes')
if '--render-check' in sys.argv:
    for frame in [45,50,55]:
        scene.frame_set(frame)
        angle=math.radians(float(angles[sample_frames.index(frame)]))
        target=center+basis@np.array([-radius*math.cos(angle),-radius*math.sin(angle),0])
        apply_left(rig,grip_local,target)
        scene.render.filepath=str(root/f'experiments/ac_driver/ik_left_{frame:03}.png')
        bpy.ops.render.render(write_still=True)
