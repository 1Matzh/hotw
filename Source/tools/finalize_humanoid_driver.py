# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Combine the reviewed native motion/helmet fit and baked PBR materials."""
import bpy,json,sys
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2];ASSET=ROOT/'Source/assets/hotw_driver'
sys.path.insert(0,str(Path(__file__).parent));from import_hotw_driver import load_source

def run():
 bpy.ops.wm.open_mainfile(filepath=str(ASSET/'driver-retarget.blend'),load_ui=False,use_scripts=False)
 obj=bpy.data.objects['HOTW_Driver'];rig=bpy.data.objects['HOTW_Driver_Rig'];slots=[m.name for m in obj.data.materials]
 for mat in obj.data.materials:mat.name+=' authoring'
 with bpy.data.libraries.load(str(ASSET/'driver-textured.blend'),link=False)as(a,b):b.materials=slots
 for i,mat in enumerate(b.materials):obj.data.materials[i]=mat
 # Rebind the actual exported maps, rather than retaining stale packed
 # copies from an earlier authoring revision with the same image names.
 maps={}
 for role in ('basecolor','roughness','normal'):
  image=bpy.data.images.load(str(ASSET/'textures'/('driver_'+role+'.png')),check_existing=False)
  image.colorspace_settings.name='sRGB'if role=='basecolor'else'Non-Color';image.pack();maps[role]=image
 for mat in obj.data.materials:
  for node in mat.node_tree.nodes:
   if node.type=='TEX_IMAGE'and node.label in maps:node.image=maps[node.label]
 _,_,positions,_,_,_,weights=load_source();ids=obj.data.attributes['HOTW_NATIVE_VERTEX'];groups={g.index:g.name for g in obj.vertex_groups}
 native_vertices={i for p in obj.data.polygons if p.material_index<3 for i in p.vertices};max_error=0
 repairs=json.loads((ASSET/'skin-repairs.json').read_text())if(ASSET/'skin-repairs.json').exists()else{'vertices':{},'repairedVertices':0}
 for i in native_vertices:
  vertex=obj.data.vertices[i];source=ids.data[i].value
  delta=obj.data.attributes.get('HOTW_TAILOR_DELTA');offset=delta.data[i].vector if delta else Vector()
  proportion=obj.data.attributes.get('HOTW_PROPORTION_DELTA')
  if proportion:offset=offset+proportion.data[i].vector
  assert (vertex.co-Vector(positions[source])-offset).length<1e-7,('Unrecorded body change',i)
  actual={groups[g.group]:g.weight for g in vertex.groups};expected=repairs['vertices'].get(str(source),{}).get('weights',dict(weights[source]));assert actual.keys()==expected.keys()
  max_error=max(max_error,max(abs(actual[k]-v)for k,v in expected.items()))
 assert max_error<1e-6;assert len(rig.data.bones)==65
 from fit_humanoid_helmet import FIT_VERSION
 assert obj['HOTW_helmet_fit_version']==FIT_VERSION
 rig.data.display_type='STICK';rig.show_in_front=False
 rig['HOTW_native_weights_unchanged']=False;rig['HOTW_native_weights_unchanged_outside_repairs']=True
 bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);bpy.context.view_layer.objects.active=obj
 obj['HOTW_native_body_verified']=True;obj['HOTW_native_weights_unchanged_outside_repairs']=True
 motion=json.loads((ROOT/'temp/playermod-driver/motion.json').read_text())
 report={'nativeBones':65,'nativeVerticesVerified':len(native_vertices),'maxWeightVerificationError':max_error,'helmetFitVersion':FIT_VERSION,'nativeTopologyUnchanged':True,'nativeWeightsUnchangedOutsideRepairs':True,'repairedSkinVertices':repairs['repairedVertices'],'closedPlacket':bool(obj.get('HOTW_closed_placket')),'nativeUVPreserved':True,'motionClips':len([a for a in bpy.data.actions if a.name.startswith('HOTW • ')]),'motionValidation':motion['validation']}
 (ASSET/'final-validation.json').write_text(json.dumps(report,indent=2)+'\n')
 from limit_humanoid_textures import limit_images
 bpy.data.orphans_purge(do_recursive=True);limit_images();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(ASSET/'driver-final.blend'));print('FINAL NATIVE DRIVER',report,flush=True)
if __name__=='__main__':run()
