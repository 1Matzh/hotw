# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""Check the reference rest edits, original native skin, and final 2K maps."""
import bpy,json,numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];ASSET=ROOT/'Source/assets/hotw_driver';OUT=ASSET/'reference-suit'

def snapshot(path):
 bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
 obj=bpy.data.objects['HOTW_Driver'];mesh=obj.data;rig=bpy.data.objects['HOTW_Driver_Rig']
 result={'positions':np.array([list(v.co)for v in mesh.vertices]),'faces':[list(f.vertices)for f in mesh.polygons],
         'weights':[[[obj.vertex_groups[g.group].name,float(g.weight)]for g in v.groups]for v in mesh.vertices],
         'bind':{b.name:np.array(b.matrix_local)for b in rig.data.bones},
         'uv':{name:np.array([list(v.uv)for v in mesh.uv_layers[name].data])for name in('SOURCE_UV','HOTW_UV')}}
 result['drivingSamples']={};rig.data.pose_position='POSE'
 for action in bpy.data.actions:
  if not action.name.startswith('HOTW • '):continue
  rig.animation_data.action=action;start,end=action.frame_range
  for frame in(start,(start+end)*.5,end):
   bpy.context.scene.frame_set(int(frame),subframe=frame%1);bpy.context.view_layer.update()
   result['drivingSamples'][action.name,str(frame)]=np.array([list(row)for name in('mixamorig6_Head','mixamorig6_LeftHand','mixamorig6_RightHand')for row in rig.pose.bones[name].matrix])
 return result

baseline=snapshot(ASSET/'driver-final.blend');candidate=snapshot(OUT/'driver-reference.blend');obj=bpy.data.objects['HOTW_Driver']
n=len(baseline['positions']);added=len(candidate['positions'])-n
assert added==205
assert baseline['faces']==candidate['faces'][:len(baseline['faces'])];assert baseline['weights']==candidate['weights'][:n]
assert all(min(face)>=n for face in candidate['faces'][len(baseline['faces']):])
assert all(set(name for name,weight in row)<={'mixamorig6_Spine2','mixamorig6_Neck','mixamorig6_Head'}and abs(sum(weight for name,weight in row)-1)<1e-6 for row in candidate['weights'][n:])
for name,m in baseline['bind'].items():np.testing.assert_allclose(m,candidate['bind'][name],atol=1e-7)
for name in baseline['uv']:np.testing.assert_allclose(baseline['uv'][name],candidate['uv'][name][:len(baseline['uv'][name])],atol=1e-7)
driving_error=0.
for sample,pose in baseline['drivingSamples'].items():
 driving_error=max(driving_error,float(np.abs(pose-candidate['drivingSamples'][sample]).max()))
 # Blender normalizes float32 pose quaternions after action-slot switches.
 np.testing.assert_allclose(pose,candidate['drivingSamples'][sample],atol=1e-6,rtol=0)
delta=np.array([list(v.vector)for v in obj.data.attributes['HOTW_REFERENCE_DELTA'].data]);np.testing.assert_allclose(candidate['positions'][:n]-baseline['positions'],delta[:n],atol=1e-7)
assert all(v.value==1 for v in list(obj.data.attributes['HOTW_REFERENCE_ADDED'].data)[n:])
assert np.isfinite(candidate['positions']).all();assert np.max(np.linalg.norm(delta,axis=1))<.085
large=np.linalg.norm(delta[:n],axis=1)>.055
if large.any():
 points=baseline['positions'][large]
 assert np.all((abs(points[:,0])<.12)&(points[:,2]>1.50)&(points[:,2]<1.68)),'Large edits must stay inside the rebuilt collar'
dimensions={image.name:list(image.size)for image in bpy.data.images if image.size[0]and image.type not in('RENDER_RESULT','COMPOSITING')}
assert all(max(s)<=2048 for s in dimensions.values()),dimensions
for name in('basecolor','normal','roughness','ao'):
 image=bpy.data.images.load(str(OUT/'textures'/('driver_'+name+'.png')),check_existing=False);assert list(image.size)==[2048,2048]
design=json.loads((OUT/'design.json').read_text());assert design['shoulderPanels']is False and design['gloveWristPanel']is False
assert design['wovenCollar'] and design['shoulderEditedVertices']>0
assert design['accentColorSRGB']==[250,111,6]
helmet=sorted({i for f in obj.data.polygons if f.material_index>=3 for i in f.vertices})
np.testing.assert_allclose(delta[helmet],np.tile([0,0,design['helmetVerticalOffsetMetres']],(len(helmet),1)),atol=1e-7)
assert len(design['gameMarks'])>=7 and 'AJ Auto Repairs'in design['gameMarks']and design['authorLogo']
assert design['shoeMarks']is False and design['originalLogoColors']and design['whiteLogoBlackOutlines']
rig=bpy.data.objects['HOTW_Driver_Rig'];rig.animation_data.action=bpy.data.actions['Reference • Standing'];bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
head=rig.pose.bones['mixamorig6_Head'];angle=head.matrix_basis.to_quaternion().angle*180/np.pi;assert abs(angle-10)<.01,angle
clips=[a.name for a in bpy.data.actions if a.name.startswith('HOTW • ')];assert len(clips)==8,clips
report={'vertices':len(candidate['positions']),'nativeBones':len(candidate['bind']),'topologyUnchanged':True,'skinWeightsUnchanged':True,'jointBindsUnchanged':True,'bothUVLayersUnchanged':True,'maximumRestEditMetres':float(np.linalg.norm(delta,axis=1).max()),'drivingAnimations':clips,'drivingPoseComparisons':len(candidate['drivingSamples']),'maximumDrivingMatrixDifference':driving_error,'gameMarks':design['gameMarks'],'originalLogoColors':True,'whiteLogoBlackOutlines':True,'shoeMarks':False,'authorLogo':True,'shoulderPanels':False,'gloveWristPanel':False,'standingHeadPitchDegrees':float(angle),'finalMaps':[2048,2048],'packedImages':dimensions}
report.update(topologyUnchanged=False,originalBodyTopologyUnchanged=True,originalSkinWeightsUnchanged=True,originalUVLayersUnchanged=True,addedNeckLiningVertices=added,helmetVerticalOffsetMetres=design['helmetVerticalOffsetMetres'],wovenCollar=True,accentColorSRGB=design['accentColorSRGB'],shoulderShape=design['shoulderShape'])
(OUT/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print('REFERENCE VALIDATION',json.dumps(report),flush=True)
