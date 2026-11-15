# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Snapshot the current runtime hand slider endpoints for Blender authoring."""
from pathlib import Path
import hashlib,json,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
FOLDER=ROOT/'experiments/hand-closure-authoring'
SOURCE=ROOT/'animations/HOTW_Horn/HOTW_Horn_Right_Hand.blend'
TARGET=ROOT/'animations/HOTW_Hand_Closure/HOTW_Hand_Closure.blend'

def main():
 assert not TARGET.exists(),'Existing authoring file must not be overwritten'
 sys.path.insert(0,str(ROOT/'tools/vendor'))
 from lupa.luajit21 import LuaRuntime
 lua=LuaRuntime(unpack_returned_tuples=True)
 def table(v):
  if isinstance(v,dict):return lua.table_from({k:table(x)for k,x in v.items()})
  if isinstance(v,list):return lua.table_from([table(x)for x in v])
  return v
 lua.execute("package.path=.....'/?.lua;'..package.path",(ROOT/'mod/lua/common').as_posix())
 lua.globals().jsonReadFile=lambda p:table(json.loads((ROOT/'mod'/p.lstrip('/')).read_text(encoding='utf-8-sig')))
 lua.globals().readFile=lambda p:(ROOT/'mod'/p.lstrip('/')).read_text(encoding='utf-8-sig')
 rig=lua.eval("require('hotw/fullBodyRig')");shift=lua.eval("require('hotw/shiftAnimation')");m=lua.eval("require('hotw/clipIK').rigMath")
 spec=rig.prepare((ROOT/'mod/hotw/rigged/driver.dae').read_text())
 meta=json.loads((ROOT/'mod/hotw/rigged/skeleton.json').read_text());phase=(meta['neutral']-1)/(meta['frames']-1)
 identity=table(np.eye(4).ravel().tolist())
 defaults=json.loads((ROOT/'mod/hotw/handsDefaults.json').read_text())['wheels']['etkc_steer']
 def pose(edit=None,state=None):return rig.pose(spec,phase,identity,edit,None,0,None,None,None,None,state)[1]
 def matrices(out):return [[out[i][j]for j in range(1,17)]for i in range(1,len(out)+1)]
 actions={}
 for kind,side in (('WHEEL',None),('LEVER RIGHT','R'),('LEVER LEFT','L')):
  samples={};target=None
  if side:
   state={'L':{},'R':{}};state[side]={'clip':'lever','time':.5,'duration':1,'weight':1}
   authored=pose(None,table(state));hand=authored[spec.names['DRIVER:RIG_HAND_'+side]]
   target=m.add(m.pos(hand),m.apply(m.rot(hand),shift.gripOffset(spec,side)))
   target=[target[i]for i in (1,2,3)]
  for frame,amount in ((1,-1),(51,0),(101,1)):
   values=json.loads(json.dumps(defaults))
   for hand in ('L','R'):values[hand]['closure']=amount if not side else 0
   edit=lua.eval("require('hotw/clipIK').liveEditor")(table(values),'R','position')
   state=None
   if side:
    state={'L':{},'R':{},'target':target,'up':[0,0,1],'closure':amount}
    state[side]={'clip':'lever','time':.5,'duration':1,'weight':1,'transition':1}
    state=table(state)
   samples[str(frame)]=matrices(pose(edit,state))
  actions[kind]={'name':'HOTW - Hand closure - '+kind,'side':side,'samples':samples,'contact':target}
 data={'schema':1,'sourceBlend':SOURCE.relative_to(ROOT).as_posix(),'sourceHash':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
       'bones':meta['bones'],'actions':actions,'frames':[1,51,101],
       'originalBlends':{p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()for p in (ROOT/'animations').rglob('*.blend')}}
 FOLDER.mkdir(parents=True,exist_ok=True);(FOLDER/'poses.json').write_text(json.dumps(data),encoding='utf-8')
 print('Prepared current wheel and lever slider endpoints; existing blends preserved.')
if __name__=='__main__':main()
