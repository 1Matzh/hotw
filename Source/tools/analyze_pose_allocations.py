# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Measure the production pose evaluator with GC suspended only inside this test."""
from pathlib import Path
import argparse,json,sys

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
parser=argparse.ArgumentParser();parser.add_argument('--label',default='before');args=parser.parse_args()
lua=LuaRuntime(unpack_returned_tuples=True)
def table(v):
    if isinstance(v,dict):return lua.table_from({k:table(x)for k,x in v.items()})
    if isinstance(v,list):return lua.table_from([table(x)for x in v])
    return v
lua.globals().jsonReadFile=lambda p:table(json.loads((root/'mod'/p.lstrip('/')).read_text()))
lua.globals().readFile=lambda p:(root/'mod'/p.lstrip('/')).read_text()
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
values=lua.execute('''
local ik=require('hotw/clipIK');local rig=require('hotw/fullBodyRig')
local settings={L={position={.01,-.01,.005},rotation={2,0,0}},R={position={-.01,0,.01},rotation={0,2,0}},arms={natural=true,bend=.08,elbowWidth=0}}
local edit=ik.liveEditor(settings,'L','position')
local spec=rig.prepare(readFile('/hotw/rigged/driver.dae'));local workspace=rig.workspace()
local wheel={1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1}
local function measure(edited,varying)
 local e=edited and edit or nil
 for i=1,120 do rig.pose(spec,.5,wheel,e,{},varying and math.sin(i*.04)*210 or 0,0,nil,nil,workspace)end
 collectgarbage('collect');collectgarbage('stop')
 local before=collectgarbage('count');local start=os.clock()
 for i=1,240 do rig.pose(spec,.5,wheel,e,{},varying and math.sin(i*.04)*210 or 0,0,nil,nil,workspace)end
 local ms=(os.clock()-start)*1000/240;local kib=(collectgarbage('count')-before)/240
 collectgarbage('restart');return ms,kib
end
local a,b=measure(false,false);local c,d=measure(true,false);local e,f=measure(true,true)
return {source={ms=a,kib=b},calibratedStill={ms=c,kib=d},calibratedTurning={ms=e,kib=f}}
''')
result={k:{field:float(v)for field,v in row.items()}for k,row in values.items()}
folder=root/'experiments/stutter-2026-11';folder.mkdir(parents=True,exist_ok=True)
(folder/f'allocations-{args.label}.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
