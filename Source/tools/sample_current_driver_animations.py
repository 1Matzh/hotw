# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Read existing HOTW motion for retargeting onto the independent new rig.

No legacy armature or weights are copied into the new character asset.
"""
from pathlib import Path
import json,sys,math
import numpy as np
ROOT=Path(__file__).resolve().parents[2];SOURCE=ROOT/'Source';WORK=ROOT/'temp/driver-rig';WORK.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(SOURCE/'tools/vendor'))
from lupa.luajit21 import LuaRuntime

def sample():
 lua=LuaRuntime(unpack_returned_tuples=True)
 def table(value):
  if isinstance(value,dict):return lua.table_from({k:table(v)for k,v in value.items()})
  if isinstance(value,list):return lua.table_from([table(v)for v in value])
  return value
 lua.globals().readFile=lambda p:(SOURCE/'mod'/p.lstrip('/')).read_text(encoding='utf-8-sig')
 lua.globals().jsonReadFile=lambda p:table(json.loads((SOURCE/'mod'/p.lstrip('/')).read_text(encoding='utf-8-sig')))
 lua.execute("package.path=.....'/?.lua;'..package.path",str(SOURCE/'mod/lua/common').replace('\\','/'))
 rig=lua.eval("require('hotw/fullBodyRig')");spec=rig.prepare((SOURCE/'mod/hotw/rigged/driver.dae').read_text())
 meta=json.loads((SOURCE/'mod/hotw/rigged/skeleton.json').read_text());phase=(meta['neutral']-1)/(meta['frames']-1)
 identity=table(np.eye(4).ravel().tolist())
 def matrices(pose):return [[float(pose[i][n])for n in range(1,17)]for i in range(1,len(meta['bones'])+1)]
 def pose(p=phase,shift=None,animation=None,idle=None):return matrices(rig.pose(spec,p,identity,None,None,0,None,None,None,None,table(shift)if shift else None,table(animation)if animation else None,table(idle)if idle else None)[1])
 neutral=pose();payload={'sourceBoneNames':[b['name']for b in meta['bones']],'parents':[b['parent']-1 for b in meta['bones']],'bind':matrices(spec.bind),'neutral':neutral,'clips':{}}
 payload['clips']['Steering']={'fps':30,'poses':[pose(i/99)for i in range(100)]}
 horn=json.loads((SOURCE/'mod/hotw/rigged/horn.json').read_text())
 payload['clips']['Horn']={'fps':horn['fps'],'poses':[pose(shift={'L':{},'R':{},'horn':{'active':0<i<horn['frames']-1,'phase':i/(horn['frames']-1)}})for i in range(horn['frames'])]}
 for side in ('R','L'):
  values=[]
  for i in range(61):
   amount=i/60
   weight=math.sin(math.pi*amount)
   state={'L':{},'R':{},'target':[-.30 if side=='R'else .30,.18,-.28],'up':[0,0,1],side:{'clip':'lever','duration':1,'time':amount,'posePhase':.5,'weight':weight,'transition':weight}}
   values.append(pose(shift=state))
  payload['clips']['Gearshift '+side]={'fps':60,'poses':values}
 closure=lua.eval("require('hotw/handClosure')")
 values=[]
 for i in range(101):
  raw=rig.pose(spec,phase,identity)[1]
  for side in ('L','R'):closure.apply(spec,raw,side,i/50-1)
  values.append(matrices(raw))
 payload['clips']['Hand closure']={'fps':30,'poses':values}
 for side,kind in [('L','down'),('R','up')]:
  values=[]
  for i in range(61):
   amount=i/60;state={'L':{},'R':{},side:{'clip':kind,'duration':1,'time':amount,'posePhase':amount,'weight':math.sin(math.pi*amount),'transition':1}}
   values.append(pose(shift=state))
  payload['clips']['Paddle '+side]={'fps':60,'poses':values}
 payload['clips']['Idle']={'fps':30,'poses':[pose(idle={'enabled':True,'phase':i/299})for i in range(300)]}
 (WORK/'animation-samples.json').write_text(json.dumps(payload,separators=(',',':')))
 for name,a in zip(payload['sourceBoneNames'],neutral):
  if 'RIG_'in name:print(name, np.asarray(a).reshape(4,4)[:3,3].round(5).tolist())
 print('SAMPLED', {k:len(v['poses'])for k,v in payload['clips'].items()},flush=True)

if __name__=='__main__':sample()
