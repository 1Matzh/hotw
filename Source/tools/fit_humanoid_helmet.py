# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Seat the owned helmet over the supplied character's original neck liner."""
import bpy,json,sys,argparse
from pathlib import Path
from math import radians
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[2];ASSET=ROOT/'Source/assets/hotw_driver'
FIT_VERSION=3
HELMET_OFFSET=-.028

def fit(obj,rig):
 previous=obj.get('HOTW_helmet_fit_version',0)
 if previous>=FIT_VERSION:return False
 head=rig.data.bones['mixamorig6_Head'].matrix_local.translation
 # Keep the chin close to the original shell while lowering the raised rear
 # rim over the original liner. Body vertices, UVs and skin stay untouched.
 rotation=Matrix.Rotation(radians(-8),3,'X');offset=Vector((0,0,HELMET_OFFSET))
 helmet={i for p in obj.data.polygons if obj.data.materials[p.material_index].name.startswith('HOTW_Helmet')for i in p.vertices}
 for i in helmet:
  if previous in(1,2):obj.data.vertices[i].co+=Vector((0,0,HELMET_OFFSET-({1:-.020,2:-.040}[previous])))
  else:obj.data.vertices[i].co=head+rotation@(obj.data.vertices[i].co-head)+offset
 obj.data.update();obj['HOTW_helmet_fit_version']=FIT_VERSION
 return True

def run():
 for name in ('driver-hotw.blend','driver-materials.blend','driver-textured.blend','driver-retarget.blend'):
  path=ASSET/name
  bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
  if fit(bpy.data.objects['HOTW_Driver'],bpy.data.objects['HOTW_Driver_Rig']):
   bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(path))
 report=json.loads((ASSET/'adaptation.json').read_text());report['helmetFit']={'version':FIT_VERSION,'pitchDegrees':-8,'restOffset':[0,0,HELMET_OFFSET],'nativeBodyAndSkinUnchanged':True}
 (ASSET/'adaptation.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':run()
