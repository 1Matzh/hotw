# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Repair isolated source skin outliers on glove tips and shoelaces."""
import bpy,json,numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];ASSET=ROOT/'Source/assets/hotw_driver'

def repair(obj):
 if obj.get('HOTW_skin_repair_version',0)>=2:return
 mesh=obj.data;groups={g.index:g.name for g in obj.vertex_groups};source=mesh.attributes['HOTW_NATIVE_VERTEX'];count=len(mesh.vertices)
 weights=np.zeros((count,len(groups)))
 for v in mesh.vertices:
  for g in v.groups:weights[v.index,g.group]=g.weight
 original=weights.copy();repair_rows={};reasons={}
 if obj.get('HOTW_skin_repair_version')and(ASSET/'skin-repairs.json').exists():repair_rows=json.loads((ASSET/'skin-repairs.json').read_text())['vertices']
 gloves={i for f in mesh.polygons if f.material_index==1 for i in f.vertices}
 shoes={i for f in mesh.polygons if f.material_index==2 for i in f.vertices}
 for i in gloves:
  side='Left'if mesh.vertices[i].co.x>0 else'Right'
  valid=[j for j,n in groups.items()if n.startswith('mixamorig6_'+side)and any(n.startswith('mixamorig6_'+side+p)for p in ('Shoulder','Arm','ForeArm','Hand'))]
  invalid=[j for j in groups if j not in valid and weights[i,j]>1e-8]
  if invalid:
   weights[i,invalid]=0;weights[i]/=weights[i].sum();reasons[i]='Foreign influence on glove'
 # Weld only for neighborhood queries; retain all original vertices and UVs.
 keys={};weld=[];members={};adjacent={}
 for i,v in enumerate(mesh.vertices):
  key=keys.setdefault(tuple(round(c,5)for c in v.co),len(keys));weld.append(key);members.setdefault(key,set()).add(i)
 for face in mesh.polygons:
  if face.material_index!=2:continue
  ids=[weld[i]for i in face.vertices]
  for a,b in zip(ids,ids[1:]+ids[:1]):adjacent.setdefault(a,set()).add(b);adjacent.setdefault(b,set()).add(a)
 for i in shoes:
  v=mesh.vertices[i]
  if not(v.co.y<.015 and .035<v.co.z<.12):continue
  center=weld[i];ring=set(adjacent.get(center,()))
  ring|={k for j in tuple(ring)for k in adjacent.get(j,())};ring.discard(center)
  neighbors=sorted({k for j in ring for k in members[j]if k in shoes})
  if len(neighbors)<6:continue
  median=np.median(original[neighbors],axis=0)
  if median.sum()<1e-6:continue
  median/=median.sum();difference=np.abs(original[i]-median).sum()
  side='Left'if v.co.x>0 else'Right'
  foot=next(j for j,n in groups.items()if n=='mixamorig6_'+side+'Foot')
  thigh=[j for j,n in groups.items()if n=='mixamorig6_'+side+'UpLeg']
  remote=any(original[i,j]>.01 and median[j]<.005 for j in thigh)
  if (difference>.25 and median[foot]>.7)or(remote and median[foot]>.5):
   weights[i]=median;reasons[i]='Isolated shoelace skin outlier'
 for i,reason in reasons.items():
  for group_index in [g.group for g in mesh.vertices[i].groups]:obj.vertex_groups[group_index].remove([i])
  for j,w in enumerate(weights[i]):
   if w>1e-8:obj.vertex_groups[j].add([i],float(w),'REPLACE')
  expected={groups[g.group]:g.weight for g in mesh.vertices[i].groups}
  repair_rows[str(source.data[i].value)]={'reason':reason,'weights':expected}
 report={'version':2,'repairedVertices':len(repair_rows),'gloveVertices':sum(v['reason'].startswith('Foreign')for v in repair_rows.values()),'shoeVertices':sum(v['reason'].startswith('Isolated')for v in repair_rows.values()),'nativeWeightsUnchangedOutsideRepairs':True,'vertices':repair_rows}
 (ASSET/'skin-repairs.json').write_text(json.dumps(report,indent=2)+'\n');obj['HOTW_skin_repair_version']=2
 adaptation_path=ASSET/'adaptation.json'
 if adaptation_path.exists():
  adaptation=json.loads(adaptation_path.read_text());adaptation.update(nativeBodyWeightsUnchanged=False,nativeWeightsUnchangedOutsideRepairs=True,repairedSkinVertices=len(repair_rows));adaptation_path.write_text(json.dumps(adaptation,indent=2)+'\n')
 print('SKIN REPAIRS',{k:v for k,v in report.items()if k!='vertices'},flush=True)

def run():
 path=ASSET/'driver-hotw.blend';bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False);repair(bpy.data.objects['HOTW_Driver']);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(path))
 known=json.loads((ASSET/'skin-repairs.json').read_text())
 for name in ('driver-materials.blend','driver-retarget.blend','driver-textured.blend'):
  path=ASSET/name
  if not path.exists():continue
  bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False);obj=bpy.data.objects['HOTW_Driver'];ids=obj.data.attributes['HOTW_NATIVE_VERTEX']
  for v in obj.data.vertices:
   row=known['vertices'].get(str(ids.data[v.index].value))
   if not row:continue
   for j in[g.group for g in v.groups]:obj.vertex_groups[j].remove([v.index])
   for group,w in row['weights'].items():obj.vertex_groups[group].add([v.index],w,'REPLACE')
  obj['HOTW_skin_repair_version']=known['version'];bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(path))
if __name__=='__main__':run()
