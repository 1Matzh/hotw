# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Reusable live poses equal independent snapshots, with bounded allocations."""
from pathlib import Path
import json
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'tools/vendor'))
from lupa.luajit21 import LuaRuntime

lua = LuaRuntime(unpack_returned_tuples=True)

def table(value):
    if isinstance(value, dict):
        return lua.table_from({k: table(v) for k, v in value.items()})
    if isinstance(value, list):
        return lua.table_from([table(v) for v in value])
    return value

lua.globals().jsonReadFile = lambda path: table(json.loads((root / 'mod' / path.lstrip('/')).read_text(encoding='utf-8')))
lua.globals().readFile = lambda path: (root / 'mod' / path.lstrip('/')).read_text(encoding='utf-8')
lua.globals().source = (root / 'mod/hotw/rigged/driver.dae').read_text(encoding='utf-8')
lua.execute("package.path=.....'/?.lua;'..package.path", str(root / 'mod/lua/common').replace('\\', '/'))
lua.execute('''
local rig=require('hotw/fullBodyRig')
local m=require('hotw/clipIK').rigMath
local expected=rig.prepare(source)
local live=rig.prepare(source)
local workspace=rig.workspace()
local wheel={1,0,0,.1,0,1,0,-.15,0,0,1,.04,0,0,0,1}
local function feet(spec,t)
  local result={}
  for _,side in ipairs({'L','R'}) do
    local ankle={unpack(spec.rest[spec.legs[side].ankle])}
    ankle[4]=ankle[4]+math.sin(t)*.04
    ankle[8]=ankle[8]+math.cos(t)*.03
    result[side]={ankle=ankle}
  end
  return result
end
local held,heldValue
for i=1,240 do
  -- Include fractional/end samples, unchanged steering with moving Body,
  -- foot motion, head movement, and returning to an earlier phase.
  local phase=i%4==0 and .5 or ((i*17)%240)/239
  wheel[4]=math.sin(i*.03)*.2
  local look={yaw=math.sin(i*.07)*.4,pitch=math.cos(i*.09)*.2}
  local a,b=rig.pose(expected,phase,wheel,nil,nil,0,.03,feet(expected,i*.03),look)
  local c,d=rig.pose(live,phase,wheel,nil,nil,0,.03,feet(live,i*.03),look,workspace)
  for bone=1,#live.nodes do for n=1,16 do
    assert(math.abs(a[bone][n]-c[bone][n])<1e-10,'Reused local differs')
    assert(math.abs(b[bone][n]-d[bone][n])<1e-10,'Reused global differs')
  end end
  if not held then held=b;heldValue=b[expected.names['DRIVER:RIG_HAND_L']][4] end
end
assert(held~=workspace.out,'Snapshot API was changed to mutable buffers')
assert(held[expected.names['DRIVER:RIG_HAND_L']][4]==heldValue,'Later poses changed a retained snapshot')
local ik=require('hotw/clipIK')
local values={L={position={.02,-.01,0},rotation={2,3,-4}},R={position={0,.01,.02},rotation={-3,4,1}},arms={natural=true,bend=.04}}
local xml,_,edit=ik.buildEditor(values,'L','position');edit.values=values
local edited=rig.prepare(xml)
local positions=ik.editorPositions(edit,values,48)
for i=1,12 do
  positions[1]=positions[1]+.001
  local a,b=rig.pose(edited,.5,wheel,edit,positions,48+i)
  -- Separate spec avoids reusing the snapshot's authored cache in this check.
  if i==1 then live=rig.prepare(xml);workspace=rig.workspace() end
  local c,d=rig.pose(live,.5,wheel,edit,positions,48+i,nil,nil,nil,workspace)
  for bone=1,#live.nodes do for n=1,16 do
    assert(math.abs(a[bone][n]-c[bone][n])<1e-10,'Editor local differs')
    assert(math.abs(b[bone][n]-d[bone][n])<1e-10,'Editor global differs')
  end end
end
local function allocation(useWorkspace)
  local spec=rig.prepare(source)
  local buffers=useWorkspace and rig.workspace() or nil
  for i=1,80 do rig.pose(spec,i/81,wheel,nil,nil,0,0,nil,nil,buffers) end
  collectgarbage('collect');collectgarbage('stop')
  local before=collectgarbage('count')
  for i=1,240 do rig.pose(spec,(i%239)/239,wheel,nil,nil,0,0,nil,nil,buffers) end
  local kib=(collectgarbage('count')-before)/240
  collectgarbage('restart')
  return kib
end
snapshotKiB=allocation(false)
workspaceKiB=allocation(true)
assert(workspaceKiB<snapshotKiB*.7,'Live pose still allocates most of the snapshot memory')
''')
print(f'PASS: 240 poses match; snapshot {lua.globals().snapshotKiB:.2f} KiB/frame, reusable {lua.globals().workspaceKiB:.2f} KiB/frame.')
