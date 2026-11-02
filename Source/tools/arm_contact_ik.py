# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Small two-segment correction over an authored pose; executed during baking."""
import numpy as np

def solve(shoulder, elbow, wrist, target, pole_direction=None):
    s,e,w,t = [np.asarray(p,dtype=float) for p in (shoulder,elbow,wrist,target)]
    upper,lower = np.linalg.norm(e-s),np.linalg.norm(w-e)
    if min(upper,lower) < 1e-6:
        raise ValueError('Degenerate arm')
    delta=t-s
    distance=np.linalg.norm(delta)
    direction=delta/distance if distance>1e-8 else (w-s)/np.linalg.norm(w-s)
    reach=float(np.clip(distance,abs(upper-lower)+1e-6,upper+lower-1e-6))
    hint=e-s if pole_direction is None else np.asarray(pole_direction,dtype=float)
    pole=hint-direction*np.dot(hint,direction)
    if np.linalg.norm(pole)<1e-7:
        axis=np.eye(3)[np.argmin(np.abs(direction))]
        pole=axis-direction*np.dot(axis,direction)
    pole/=np.linalg.norm(pole)
    along=(upper*upper-lower*lower+reach*reach)/(2*reach)
    height=np.sqrt(max(0,upper*upper-along*along))
    return s+direction*along+pole*height,s+direction*reach

def apply_arm(rig, grip_local, target_grip, side, pole_direction):
    import bpy
    from mathutils import Vector
    original={bone.name:bone.matrix.copy() for bone in rig.pose.bones}
    assert side in ('L','R')
    upper='DRIVER:RIG_Arm_'+side
    fore='DRIVER:RIG_ForeArm_'+side
    hand='DRIVER:RIG_HAND_'+side
    s,e,w=[original[name].translation.copy() for name in (upper,fore,hand)]
    grip_offset=original[hand].to_3x3()@grip_local
    desired=Vector(target_grip)-grip_offset
    new_e,new_w=map(Vector,solve(s,e,w,desired,pole_direction))
    upper_rotation=(e-s).rotation_difference(new_e-s).to_matrix().to_4x4()
    lower_rotation=(w-e).rotation_difference(new_w-new_e).to_matrix().to_4x4()
    targets={name:matrix.copy() for name,matrix in original.items()}
    targets[upper]=upper_rotation@original[upper]
    targets[upper].translation=s
    lower_names=[fore]+[b.name for b in rig.data.bones[fore].children_recursive]
    hand_names={hand}|{b.name for b in rig.data.bones[hand].children_recursive}
    for name in lower_names:
        if name in hand_names:
            targets[name].translation=original[name].translation+new_w-w
        else:
            targets[name]=lower_rotation@original[name]
            targets[name].translation=new_e+lower_rotation.to_3x3()@(original[name].translation-e)
    for bone in rig.pose.bones:
        if bone.parent:
            relative=bone.parent.bone.matrix_local.inverted()@bone.bone.matrix_local
            bone.matrix_basis=relative.inverted()@targets[bone.parent.name].inverted()@targets[bone.name]
        else:
            bone.matrix_basis=bone.bone.matrix_local.inverted()@targets[bone.name]
    bpy.context.view_layer.update()
    error=(rig.pose.bones[hand].matrix@grip_local-Vector(target_grip)).length
    shoulder_error=(rig.pose.bones[upper].matrix.translation-s).length
    other='DRIVER:RIG_HAND_'+('R' if side=='L' else 'L')
    other_error=max(abs(rig.pose.bones[other].matrix[i][j]-original[other][i][j]) for i in range(4) for j in range(4))
    assert shoulder_error<1e-5 and other_error<1e-5
    return {'grip_error_m':error,'shoulder_error_m':shoulder_error,'other_matrix_error':other_error,'side':side,'elbow_position':list(new_e),
            'requested_wrist_shift_m':(desired-w).length}
