# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Keep the thenar pad on the palm; restrict forearm influence to the wrist."""
import bpy,json,sys,argparse
from pathlib import Path
from mathutils import Vector,kdtree
ASSET=Path(__file__).resolve().parents[1]/'assets/original_driver'
sys.path.insert(0,str(Path(__file__).parent))
from refine_original_driver_skin import smooth

def refine_palm(obj,rig):
 names={g.index:g.name for g in obj.vertex_groups};deform={b.name for b in rig.data.bones if b.use_deform}
 glove={v.index for v in obj.data.vertices if any(names[g.group]=='PART_Gloves'for g in v.groups)}
 # The detached cuff islands deliberately stay attached to the forearm.
 adjacency={i:[]for i in glove}
 for e in obj.data.edges:
  a,b=e.vertices
  if a in glove and b in glove:adjacency[a].append(b);adjacency[b].append(a)
 pending=set(glove);cuffs=set()
 while pending:
  i=pending.pop();stack=[i];component=[i]
  while stack:
   for j in adjacency[stack.pop()]:
    if j in pending:pending.remove(j);stack.append(j);component.append(j)
  if len(component)<500:cuffs.update(component)
 count=0;thenar_count=0;max_forearm=0
 for side,sign in [('l',1),('r',-1)]:
  h=rig.data.bones['hand.'+side];inverse=h.matrix_local.inverted();thumb=rig.data.bones['thumb1.'+side]
  direction=(thumb.tail_local-thumb.head_local).normalized();hand='hand.'+side;thumb_name='thumb1.'+side
  cuff_side=[i for i in cuffs if obj.data.vertices[i].co.x*sign>0]
  # The cuff is oblique around the wrist: a global longitudinal percentile
  # misses the thumb-side edge. Distances to its complete surface retain that
  # shared edge on every side of the cuff.
  rim=cuff_side
  cuff_tree=kdtree.KDTree(len(rim))
  for i in rim:cuff_tree.insert(obj.data.vertices[i].co,i)
  cuff_tree.balance()
  for i in glove-cuffs:
   vertex=obj.data.vertices[i]
   if vertex.co.x*sign<=0:continue
   local=inverse@vertex.co;along=local.y
   if not -.015<along<.09:continue
   weights={names[g.group]:g.weight for g in vertex.groups if names[g.group]in deform}
   # The previous 0..5 cm wrist blend extended into the thumb pad, where up
   # to 75% forearm weight pulled the palm inward when the hand rotated.
   remove=smooth((along+.012)/.034)
   for name in list(weights):
    if 'forearm'in name:
     delta=weights[name]*remove;weights[name]-=delta;weights[hand]=weights.get(hand,0)+delta
   radial=smooth((local.x*sign-.020)/.026)
   gate=radial*smooth((along+.003)/.023)*(1-smooth((along-.055)/.032))
   if gate>1e-4:
    progress=(vertex.co-thumb.head_local).dot(direction)/thumb.length
    target=.10+.65*smooth((progress+.15)/1.10)
    pool=weights.get(hand,0)+weights.get(thumb_name,0)
    old=weights.get(thumb_name,0);new=old*(1-gate)+pool*target*gate
    weights[thumb_name]=new;weights[hand]=pool-new;thenar_count+=1
   # Anchor the real cuff rim, then fade by distance from that rim. A purely
   # longitudinal wrist blend wrongly reaches into the asymmetric thumb pad.
   # Keeping the shared edge on the forearm prevents an opening at the cuff.
   _,_,rim_distance=cuff_tree.find(vertex.co)
   seam=1-smooth((rim_distance-.002)/.015)
   if seam>0:
    weights={n:w*(1-seam)for n,w in weights.items()}
    forearm='c_forearm_twist.'+side;weights[forearm]=weights.get(forearm,0)+seam
   entries=sorted(((n,w)for n,w in weights.items()if w>1e-7),key=lambda v:-v[1])[:4];total=sum(w for _,w in entries)
   for g in list(vertex.groups):
    if names[g.group]in deform:obj.vertex_groups[names[g.group]].remove([i])
   for name,weight in entries:obj.vertex_groups[name].add([i],weight/total,'REPLACE')
   if along>=.025 and rim_distance>.020:max_forearm=max(max_forearm,sum(w/total for n,w in entries if 'forearm'in n))
   count+=1
 assert max_forearm<1e-5,max_forearm
 coincident={}
 for i in glove:
  vertex=obj.data.vertices[i];coincident.setdefault(tuple(round(x,6)for x in vertex.co),[]).append(i)
 matched=0
 for ids in coincident.values():
  if len(ids)<2:continue
  side='l'if obj.data.vertices[ids[0]].co.x>0 else'r'
  if any(i in cuffs for i in ids):weights={'c_forearm_twist.'+side:1.}
  else:
   weights={}
   for i in ids:
    for g in obj.data.vertices[i].groups:
     if names[g.group]in deform:weights[names[g.group]]=weights.get(names[g.group],0)+g.weight/len(ids)
  entries=sorted(weights.items(),key=lambda p:-p[1])[:4];total=sum(w for _,w in entries)
  for i in ids:
   for g in list(obj.data.vertices[i].groups):
    if names[g.group]in deform:obj.vertex_groups[names[g.group]].remove([i])
   for name,w in entries:obj.vertex_groups[name].add([i],w/total,'REPLACE')
  matched+=len(ids)
 return {'vertices':count,'thenarVertices':thenar_count,'palmForearmMax':max_forearm,'cuffVerticesPreserved':len(cuffs),'matchedSeamVertices':matched,'topologyChanged':False,'maxInfluences':4}

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--input',type=Path,default=ASSET/'driver-rigged.blend');parser.add_argument('--output',type=Path,default=ASSET/'driver-glove-refined.blend')
 args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]if'--'in sys.argv else[])
 bpy.ops.wm.open_mainfile(filepath=str(args.input),load_ui=False,use_scripts=False)
 report=refine_palm(bpy.data.objects['HOTW_Driver'],bpy.data.objects['HOTW_Driver_Rig'])
 bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(args.output))
 args.output.with_suffix('.palm.json').write_text(json.dumps(report,indent=2)+'\n');print('PALM REFINED',report,flush=True)
