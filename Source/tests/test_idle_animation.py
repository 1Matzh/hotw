# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Authored idle loop, additive contacts, shift priority and simulation clock."""
from pathlib import Path
import json,sys,hashlib
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
def table(v):
    if isinstance(v,dict):return lua.table_from({k:table(x)for k,x in v.items()})
    if isinstance(v,list):return lua.table_from([table(x)for x in v])
    return v
payload=json.loads((root/'mod/hotw/rigged/idle.json').read_text())
assert payload['sourceHash']==hashlib.sha256((root/'animations/HOTW_Idle/HOTW_Idle_300_Frames.blend').read_bytes()).hexdigest()
assert payload['frames']==300 and payload['fps']==30
identity=[0,0,0,0,0,0,1]
for group in (payload['joints'],payload['arms']):
    for values in group.values():
        assert len(values)==300*7 and values[:7]==identity and values[-7:]==identity
reads={}
def read_json(p):
    reads[p]=reads.get(p,0)+1
    return table(json.loads((root/'mod'/p.lstrip('/')).read_text(encoding='utf-8')))
lua.globals().jsonReadFile=read_json
lua.globals().readFile=lambda p:(root/'mod'/p.lstrip('/')).read_text(encoding='utf-8')
lua.globals().source=(root/'mod/hotw/rigged/driver.dae').read_text()
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
lua.execute('''
package.loaded['hotw/calibrationFiles']={get=function()return{wheels={}}end}
local rig=require('hotw/fullBodyRig');local idle=require('hotw/idleAnimation');local m=require('hotw/clipIK').rigMath
local identity={1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1}
local function copy(p)local out={};for i,a in ipairs(p)do out[i]={unpack(a)}end;return out end
local active={enabled=true,phase=0};local shift={L={},R={}}
local cases=0;local motion=0
for _,sizes in ipairs({{body=1,hands=1,feet=1},{body=.8,hands=1.3,feet=1},{body=1.25,hands=.7,feet=1}})do
 local spec=rig.prepare(source,nil,sizes);local workspace=rig.workspace()
 for _,steer in ipairs({.2,(spec.neutral-1)/(spec.frames-1),.8})do
  local look={yaw=.2,pitch=-.1}
  local _,base=rig.pose(spec,steer,identity,nil,nil,0,nil,nil,look);base=copy(base)
  for _,phase in ipairs({0,.12,.25,.4,.55,.7,.9,.999999,1})do
   active.phase=phase
   local _,pose=rig.pose(spec,steer,identity,nil,nil,0,nil,nil,look,workspace,shift,nil,active)
   for i,b in ipairs(spec.nodes)do
    local allowed=spec.sides[i]or b.name=='DRIVER:RIG_Nek'or b.name=='DRIVER:RIG_Head'or b.name:find('DRIVER:RIG_Eye_',1,true)==1
    for n=1,16 do
     assert(pose[i][n]==pose[i][n]and math.abs(pose[i][n])<10,'Invalid idle pose')
     local change=math.abs(pose[i][n]-base[i][n]);motion=math.max(motion,change)
     if not allowed or phase==0 or phase==1 then assert(change<.00001,'Idle moved fixed body/pedals or broke the loop')end
     if phase==.999999 then assert(change<.0001,'Idle loop has a seam: '..b.name..' n='..n..' delta='..change)end
    end
   end
   for _,side in ipairs({'L','R'})do
    local h=spec.names['DRIVER:RIG_HAND_'..side]
    for n=1,16 do assert(math.abs(pose[h][n]-base[h][n])<.000001,'Idle moved wrist off calibrated steering grip')end
    for _,kind in ipairs({'Index','Middle','Ring','Pinkie'})do
     local start=side=='R'and 4 or 1
     for j=0,1 do
      local a=spec.names['DRIVER:HAND_'..kind..(start+j)];local b=a+1
      assert(math.abs(m.length(m.sub(m.pos(pose[a]),m.pos(pose[b])))-m.length(m.sub(m.pos(base[a]),m.pos(base[b]))))<.00001,'Idle stretched a finger')
     end
    end
   end
   cases=cases+1
  end
  -- Editing returns to the precise baseline and never modifies cached clips.
  active.enabled=false
  local _,pose=rig.pose(spec,steer,identity,nil,nil,0,nil,nil,look,workspace,shift,nil,active)
  for i in ipairs(spec.nodes)do for n=1,16 do assert(math.abs(pose[i][n]-base[i][n])<1e-8,'Editor idle leaked into calibration')end end
  active.enabled=true
 end
 -- A fully engaged shifter or paddle owns the animated hand completely.
 for _,side in ipairs({'L','R'})do
  local s={L={},R={},target={side=='R'and-.3 or .3,.18,-.28},up={0,0,1},gripRotation={10,80,-5}}
  s[side]={clip='lever',duration=1,time=.5,weight=1,transition=1}
  local _,base=rig.pose(spec,.5,identity,nil,nil,0,nil,nil,nil,nil,s);base=copy(base)
  active.phase=.55
  local _,pose=rig.pose(spec,.5,identity,nil,nil,0,nil,nil,nil,workspace,s,nil,active)
  for i in ipairs(spec.nodes)do if spec.sides[i]==side then for n=1,16 do assert(math.abs(pose[i][n]-base[i][n])<.000001,'Idle fought the shifter animation')end end end
  s.target=nil;s[side]={clip=side=='R'and'up'or'down',duration=1,time=.5}
  local _,base=rig.pose(spec,.5,identity,nil,nil,0,nil,nil,nil,nil,s);base=copy(base)
  local _,pose=rig.pose(spec,.5,identity,nil,nil,0,nil,nil,nil,workspace,s,nil,active)
  for i in ipairs(spec.nodes)do if spec.sides[i]==side then for n=1,16 do assert(math.abs(pose[i][n]-base[i][n])<.000001,'Idle fought the paddle animation')end end end
 end
end
assert(motion>.01,'Authored idle never moved')
idle.reset();local p=idle.step(.1,42,false).phase
assert(p>0);idle.step(0,42,false);assert(idle.diagnostics().phase==p,'Pause advanced idle')
idle.step(.1,42,true);assert(idle.diagnostics().phase==p and not idle.diagnostics().enabled,'Editor advanced idle')
core_replay={state={state='playback',framePositionSeconds=4,loadedFile='test'}}
local p=idle.step(.01,42,false).phase
core_replay.state.paused=true;idle.step(.1,42,false);assert(idle.diagnostics().phase==p,'Replay pause advanced idle')
core_replay.state.framePositionSeconds=1;idle.step(.1,42,false)
assert(math.abs(idle.diagnostics().phase-1/idle.diagnostics().duration)<1e-9,'Replay seek did not sample the matching idle pose')
core_replay=nil;idle.reset();assert(idle.diagnostics().phase==0)
print('PASS: '..cases..' idle poses, exact loop, calibrated wrists/pedals, finger lengths, head aim, shift priority, editors, pause and replay seek.')
''')
assert reads['/hotw/rigged/idle.json']==1,'Idle asset reloaded during animation'
