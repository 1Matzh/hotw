# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Calibrated steering keeps snapshots independent and allocations bounded after edits."""
from pathlib import Path
import json,sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
def table(value):
    if isinstance(value,dict):return lua.table_from({k:table(v)for k,v in value.items()})
    if isinstance(value,list):return lua.table_from([table(v)for v in value])
    return value
lua.globals().readFile=lambda p:(root/'mod'/p.lstrip('/')).read_text()
lua.globals().jsonReadFile=lambda p:table(json.loads((root/'mod'/p.lstrip('/')).read_text()))
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
result=lua.execute('''
local ik=require('hotw/clipIK');local rig=require('hotw/fullBodyRig')
local cfg={L={position={.01,-.02,0},rotation={3,-2,1}},R={position={-.01,0,.01},rotation={-2,3,1}},arms={natural=true,bend=.04}}
local edit=ik.liveEditor(cfg,'L','position');local spec=rig.prepare(readFile('/hotw/rigged/driver.dae'));local work=rig.workspace()
local wheel={1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1}
local snapshot=ik.liveEditorPose(edit,73);local saved=snapshot[spec.names['DRIVER:RIG_HAND_R']][4]
for i=1,240 do
 local angle=math.sin(i*.041)*350
 local expected=ik.liveEditorPose(edit,angle)
 local actual=ik.liveEditorPose(edit,angle,work.editor)
 for b=1,#spec.nodes do for n=1,16 do assert(math.abs(expected[b][n]-actual[b][n])<1e-10,'Cached interpolation changed pose')end end
 rig.pose(spec,.5,wheel,edit,{},angle,0,nil,nil,work)
end
assert(snapshot[spec.names['DRIVER:RIG_HAND_R']][4]==saved,'A later pose mutated an independent snapshot')
local firstCache=edit.poseCache
cfg.R.position[1]=cfg.R.position[1]+.03;edit.revision=edit.revision+1
local adjusted=ik.liveEditorPose(edit,73)
assert(edit.poseCache~=firstCache and math.abs(adjusted[spec.names['DRIVER:RIG_HAND_R']][4]-saved)>.005,'Edit revision retained stale contact')
for i=1,400 do rig.pose(spec,.5,wheel,edit,{},math.sin(i*.041)*350,0,nil,nil,work)end
collectgarbage('collect');collectgarbage('stop');local before=collectgarbage('count')
for i=1,400 do rig.pose(spec,.5,wheel,edit,{},math.sin(i*.041)*350,0,nil,nil,work)end
local kib=(collectgarbage('count')-before)/400;collectgarbage('restart')
assert(kib<20,'Calibrated steering allocation regression: '..kib..' KiB/frame')
local count=0;for _ in pairs(edit.poseCache.frames)do count=count+1 end
assert(count<=spec.frames,'Frame cache grows beyond the source animation')
return kib
''')
print(f'PASS: 240 exact cached/snapshot poses; revision invalidation, independent snapshots, bounded frame cache; {result:.2f} KiB/frame.')
