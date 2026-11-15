# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Export authored wheel/lever finger deltas without modifying the saved blend."""
from pathlib import Path
import hashlib,json,math
import bpy
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'animations/HOTW_Hand_Closure/HOTW_Hand_Closure.blend'
FOLDER=ROOT/'experiments/hand-closure-authoring'
OUTPUT=ROOT/'mod/hotw/rigged/hand-closure.json'
def matrix(a):return Matrix([a[i:i+4]for i in range(0,16,4)])
def flat(a):return [round(float(v),9)for row in a for v in row]
def error(a,b):return max(abs(a[r][c]-b[r][c])for r in range(4)for c in range(4))
def main():
 before=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
 bpy.ops.wm.open_mainfile(filepath=str(SOURCE));scene=bpy.context.scene
 rig=next(o for o in scene.objects if o.type=='ARMATURE')
 meta=json.loads(bpy.data.texts['HOTW • rig metadata (preserve)'].as_string())
 assert meta['purpose']=='hand closure endpoints'
 seed=json.loads((FOLDER/'poses.json').read_text(encoding='utf-8'))
 bones=seed['bones'];lookup={b['name']:i for i,b in enumerate(bones)}
 parents={b['name']:bones[b['parent']-1]['name']if b['parent']else None for b in bones}
 names=meta['runtimeBoneNames']
 correction={n:matrix(meta['blenderRest'][n]).inverted()@matrix(meta['runtimeBind'][i])for i,n in enumerate(names)}
 result={'schema':1,'frames':101,'neutralFrame':51,'sourceHash':before,'clips':{'wheel':{},'lever':{}}}
 report={'sourceHash':before,'actions':{},'frames':101}
 identity=Matrix.Identity(4)
 for kind in ('WHEEL','LEVER RIGHT','LEVER LEFT'):
  action=bpy.data.actions[meta['actions'][kind]];rig.animation_data.action=action
  sideNames={side:[b['name']for b in bones if b['name'].startswith('DRIVER:HAND_')and (('_'+side+'_')in b['name']or b['name'].endswith(('4','5','6')if side=='R'else ('1','2','3'))and 'Thumb'not in b['name'])]for side in ('L','R')}
  sides=('L','R')if kind=='WHEEL'else ('R',)if kind=='LEVER RIGHT'else ('L',)
  reference={n:matrix(seed['actions'][kind]['samples']['51'][lookup[n]])for n in names}
  localRef={n:reference[parents[n]].inverted()@reference[n]for side in sides for n in sideNames[side]}
  entries={side:{'neutralIdentity':True,'fingers':{n:[]for n in sideNames[side]}}for side in sides}
  changed={side:set()for side in sides};maxTranslation=0;neutralErrors={}
  for frame in range(1,102):
   scene.frame_set(frame);bpy.context.view_layer.update();evaluated=rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
   pose={n:evaluated.pose.bones[n].matrix@correction[n]for n in names}
   for side,entry in entries.items():
    for n,track in entry['fingers'].items():
     local=pose[parents[n]].inverted()@pose[n]
     assert max(abs(v-1)for v in local.to_scale())<3e-5,('Finger scaled',kind,frame,n)
     delta=localRef[n].inverted()@local
     if delta.translation.length<1e-5:delta.translation=(0,0,0)
     if error(delta,identity)<2e-5:delta=identity.copy()
     assert all(math.isfinite(v)for row in delta for v in row)
     track.extend(flat(delta))
     maxTranslation=max(maxTranslation,delta.translation.length)
     if frame==51 and error(delta,identity)>1e-8:
      entry['neutralIdentity']=False;neutralErrors[n]=error(delta,identity)
     if frame in (1,51,101):
      old=matrix(seed['actions'][kind]['samples'][str(frame)][lookup[parents[n]]]).inverted()@matrix(seed['actions'][kind]['samples'][str(frame)][lookup[n]])
      if error(local,old)>3e-5:changed[side].add(n)
  destination=result['clips']['wheel'if kind=='WHEEL'else 'lever'];destination.update(entries)
  report['actions'][kind]={'action':action.name,'changedFingers':{s:sorted(v)for s,v in changed.items()},'maxTranslationDelta':maxTranslation,'neutralIdentity':{s:v['neutralIdentity']for s,v in entries.items()},'neutralErrors':neutralErrors}
 print('HAND_CLOSURE_CHECK',json.dumps(report))
 assert all(entry['neutralIdentity']for entry in result['clips']['wheel'].values()),'Wheel frame 51 must retain the reference grip'
 OUTPUT.write_text(json.dumps(result,separators=(',',':')),encoding='utf-8')
 assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==before
 report['bytes']=OUTPUT.stat().st_size;(FOLDER/'export.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
 print('HAND_CLOSURE_EXPORTED',json.dumps(report))
if __name__=='__main__':main()
