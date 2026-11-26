# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Fit a closed, one-sided front placket without changing topology or skin."""
import bpy,numpy as np,json
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2];ASSET=ROOT/'Source/assets/hotw_driver'

def tailor(obj):
 if obj.get('HOTW_placket_version',0)>=2:return
 points=np.array([list(v.co)for v in obj.data.vertices]);delta=np.zeros_like(points);normals={}
 previous=obj.data.attributes.get('HOTW_TAILOR_DELTA')
 if obj.get('HOTW_closed_placket')and previous:
  old=np.array([list(v.vector)for v in previous.data]);points-=old
 # The source zipper is an inflated, separate ribbon. Bring it back onto
 # the local torso surface and retain only a subtle overlapping cloth edge.
 for i,(x,y,z)in enumerate(points):
  if not(-.013<x<.027 and .91<z<1.476 and y<-.035):continue
  near=points[(abs(points[:,2]-z)<.022)&(abs(points[:,0])>.027)&(abs(points[:,0])<.063)&(points[:,1]<-.025)]
  if len(near)<6:continue
  a=np.c_[np.ones(len(near)),near[:,0],near[:,0]**2,near[:,2]-z]
  fit=np.linalg.lstsq(a,near[:,1],rcond=None)[0];surface=float(np.array([1,x,x*x,0])@fit)
  # A flat lapel comes from the left panel and closes over the right panel.
  target=surface-.0008
  if y<surface-.003:
   delta[i,1]=min(.026,target-y);normals[i]=Vector((fit[1]+2*fit[2]*x,-1,fit[3])).normalized()
 for v,p,d in zip(obj.data.vertices,points,delta):v.co=Vector(p+d)
 attribute=obj.data.attributes.get('HOTW_TAILOR_DELTA')or obj.data.attributes.new('HOTW_TAILOR_DELTA','FLOAT_VECTOR','POINT')
 attribute.data.foreach_set('vector',delta.reshape(-1));obj.data.update()
 # Imported custom normals still described the inflated ribbon. Update
 # those corners too; otherwise its old raised silhouette remains in light.
 corners=[n.vector.copy()for n in obj.data.corner_normals]
 for loop in obj.data.loops:
  if loop.vertex_index in normals:corners[loop.index]=normals[loop.vertex_index]
 obj.data.normals_split_custom_set(corners);obj.data.update();obj['HOTW_closed_placket']=True;obj['HOTW_placket_version']=2
 report={'changedVertices':int(np.count_nonzero(np.linalg.norm(delta,axis=1))),'maxDisplacementMetres':float(np.linalg.norm(delta,axis=1).max()),'topologyAndNativeWeightsUnchanged':True,'closure':'Left panel overlaps right; continuous print and single visible edge'}
 (ASSET/'tailoring.json').write_text(json.dumps(report,indent=2)+'\n');print('CLOSED PLACKET',report,flush=True)

def run():
 path=ASSET/'driver-hotw.blend';bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False);tailor(bpy.data.objects['HOTW_Driver']);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(path))
if __name__=='__main__':run()
