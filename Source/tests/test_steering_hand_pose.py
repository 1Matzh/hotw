# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""The runtime retains the original open finger locals for every steering pose."""
from pathlib import Path
import sys,json
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
def table(v):
 if isinstance(v,dict):return lua.table_from({k:table(x)for k,x in v.items()})
 if isinstance(v,list):return lua.table_from([table(x)for x in v])
 return v
asset=json.loads((root/'mod/hotw/rigged/shifts.json').read_text());assert 'wheelGrip'not in asset
lua.globals().jsonReadFile=lambda p:table(json.loads((root/'mod'/p.lstrip('/')).read_text()))
lua.globals().readFile=lambda p:(root/'mod'/p.lstrip('/')).read_text()
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
lua.execute("""
local rig=require('hotw/fullBodyRig');local m=require('hotw/clipIK').rigMath
local source=readFile('/hotw/rigged/driver.dae');local identity={1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1}
local count=0
for _,sizes in ipairs({{body=1,hands=1,feet=1},{body=.8,hands=1.13,feet=1.2},{body=1.3,hands=.7,feet=.8}})do
 local spec=rig.prepare(source,nil,sizes)
 for _,phase in ipairs({0,.1,.25,49/99,.7,.9,1})do
  local _,pose=rig.pose(spec,phase,identity,nil,nil,0)
  for i,b in ipairs(spec.nodes)do
   if b.name:match('^DRIVER:HAND_')then
    local expected=m.sample(spec.poses,i,100,phase);local actual=m.relative(pose[b.parent],pose[i])
    for _,n in ipairs({4,8,12})do expected[n]=expected[n]*sizes.hands end
    for n=1,16 do assert(math.abs(expected[n]-actual[n])<1e-8,'Original open finger pose changed: '..b.name)end
    count=count+1
   end
  end
 end
end
assert(count==630,'Not all fingers/steering/sizes exercised')
""")
print('PASS: only the original open grip is packaged; 630 original finger transforms across steering/size cases.')
