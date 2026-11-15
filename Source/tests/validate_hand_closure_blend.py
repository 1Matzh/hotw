# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Read-only Blender validation of editable hand slider endpoints."""
from pathlib import Path
import hashlib,json,math
import bpy
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[1]
FOLDER=ROOT/'experiments/hand-closure-authoring'
TARGET=ROOT/'animations/HOTW_Hand_Closure/HOTW_Hand_Closure.blend'
def mat(a):return Matrix([a[i:i+4]for i in range(0,16,4)])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 originalHashes={p:sha(p)for p in (ROOT/'animations').rglob('*.blend')}
 before=sha(TARGET);data=json.loads((FOLDER/'poses.json').read_text(encoding='utf-8'))
 bpy.ops.wm.open_mainfile(filepath=str(TARGET));scene=bpy.context.scene
 rig=next(o for o in scene.objects if o.type=='ARMATURE')
 meta=json.loads(bpy.data.texts['HOTW • rig metadata (preserve)'].as_string())
 names=meta['runtimeBoneNames'];lookup={b['name']:i for i,b in enumerate(data['bones'])}
 correction={n:mat(meta['blenderRest'][n]).inverted()@mat(meta['runtimeBind'][i])for i,n in enumerate(names)}
 exported=json.loads((ROOT/'mod/hotw/rigged/hand-closure.json').read_text())
 assert exported['sourceHash']==before and exported['frames']==101
 max_error=0;max_gap=0;count=0
 assert len(bpy.data.actions)==3
 assert(scene.frame_start,scene.frame_end)==(1,101)
 assert all(image.packed_file for image in bpy.data.images if image.source=='FILE')
 assert not any(not c.mute for pb in rig.pose.bones for c in pb.constraints)
 for n in meta['fingerBones']:
  pb=rig.pose.bones[n]
  assert not pb.bone.hide and not pb.bone.hide_select and not pb.bone.use_connect,n
  assert not any(pb.lock_location)and not any(pb.lock_rotation),n
  assert any(c.is_visible for c in pb.bone.collections),n
 for kind,entry in data['actions'].items():
  rig.animation_data.action=bpy.data.actions[entry['name']]
  reference={n:mat(entry['samples']['51'][lookup[n]])for n in names}
  parents={b['name']:data['bones'][b['parent']-1]['name']if b['parent']else None for b in data['bones']}
  sides=('L','R')if kind=='WHEEL'else ('R',)if kind=='LEVER RIGHT'else ('L',)
  clips=exported['clips']['wheel'if kind=='WHEEL'else 'lever']
  fingerNames={n for side in sides for n in clips[side]['fingers']}
  for frame in range(1,102):
   scene.frame_set(frame);bpy.context.view_layer.update()
   pose={n:rig.pose.bones[n].matrix@correction[n]for n in names}
   if kind!='WHEEL':
    for n in fingerNames:
     pb=rig.pose.bones[n]
     if pb.parent.name.startswith('DRIVER:HAND_'):
      gap=(pb.head-pb.parent.tail).length;max_gap=max(max_gap,gap);assert gap<2e-6,(kind,frame,n,gap)
   for n in names:
    assert all(math.isfinite(v)for row in pose[n]for v in row)
    if n not in fingerNames:
     assert max(abs(pose[n][r][c]-reference[n][r][c])for r in range(4)for c in range(4))<3e-5,(kind,frame,n,'Non-finger moved')
   for side in sides:
    for n,track in clips[side]['fingers'].items():
     ref=reference[parents[n]].inverted()@reference[n]
     local=pose[parents[n]].inverted()@pose[n]
     actual=ref.inverted()@local
     expected=mat(track[(frame-1)*16:frame*16])
     err=max(abs(actual[r][c]-expected[r][c])for r in range(4)for c in range(4))
     max_error=max(max_error,err);assert err<3e-5,(kind,frame,n,err)
   count+=1
 for path,expected in originalHashes.items():assert sha(path)==expected,path
 rig.animation_data.action=bpy.data.actions[meta['actions']['WHEEL']];scene.frame_set(101);bpy.context.view_layer.update()
 if rig.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
 points=[rig.matrix_world@rig.pose.bones[n].matrix.translation for n in meta['fingerBones']]
 focus=sum(points,Vector())/len(points)
 scene.camera.location=focus+Vector((.05,.8,.3));scene.camera.rotation_euler=(focus-scene.camera.location).to_track_quat('-Z','Y').to_euler()
 scene.camera.data.type='ORTHO';scene.camera.data.ortho_scale=.65
 scene.render.engine='CYCLES';scene.cycles.samples=16;scene.render.resolution_x=1000;scene.render.resolution_y=750;scene.render.resolution_percentage=100
 scene.render.filepath=str(FOLDER/'preview.png');bpy.ops.render.render(write_still=True)
 assert sha(TARGET)==before
 rig.animation_data.action=bpy.data.actions[meta['actions']['LEVER LEFT']];scene.frame_set(101);bpy.context.view_layer.update()
 for obj in scene.objects:
  if obj.type=='MESH':obj.hide_render=obj.name!='rig_hotw_gloves_L0'
 hand=rig.pose.bones['DRIVER:RIG_HAND_L'].matrix.translation
 index=rig.pose.bones['DRIVER:HAND_Index1'].matrix.translation
 nextIndex=rig.pose.bones['DRIVER:HAND_Index2'].matrix.translation
 pinkie=rig.pose.bones['DRIVER:HAND_Pinkie1'].matrix.translation
 radial=(index-pinkie).normalized();forward=(index-hand).normalized();normal=radial.cross(forward).normalized()
 if normal.dot(nextIndex-index)<0:normal.negate()
 focus=hand+forward*.085;scene.camera.location=focus+normal*.4+radial*.12-forward*.14
 scene.camera.rotation_euler=(focus-scene.camera.location).to_track_quat('-Z','Y').to_euler();scene.camera.data.ortho_scale=.28
 scene.render.filepath=str(FOLDER/'lever-links-preview.png');bpy.ops.render.render(write_still=True)
 result={'success':True,'maxLeverJointGap':max_gap,'endpointPoses':count,'maxRuntimeMatrixError':max_error,'editableFingerBones':len(meta['fingerBones']),'packedTextures':True,'preservedExistingBlends':len(originalHashes),'blendSHA256':before}
 (FOLDER/'validation.json').write_text(json.dumps(result,indent=2));print('HAND_CLOSURE_VALIDATED',json.dumps(result))
if __name__=='__main__':main()
