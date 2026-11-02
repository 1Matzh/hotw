# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Live placement opens without baking; edited poses match saved steering clips."""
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

lua.globals().readAsset = lambda p: (root / 'mod' / p.lstrip('/')).read_text(encoding='utf8')
lua.globals().readJsonAsset = lambda p: table(json.loads((root / 'mod' / p.lstrip('/')).read_text(encoding='utf8')))
lua.execute("package.path=.....'/?.lua;'..package.path", str(root / 'mod/lua/common').replace('\\', '/'))
lua.execute(r'''
function deepcopy(x)if type(x)~='table'then return x end local r={}for k,v in pairs(x)do r[k]=deepcopy(v)end return r end
local disk={};local writes=0;local reads=0
function readFile(p)reads=reads+1;return disk[p]or readAsset(p)end
function writeFile(p,v)writes=writes+1;disk[p]=v;return true end
function jsonReadFile(p)
 if p:sub(1,10)=='/settings/'then return deepcopy(disk[p])end
 return readJsonAsset(p)
end
function jsonWriteFile(p,v)writes=writes+1;disk[p]=deepcopy(v)end
FS={fileExists=function(_,p)return disk[p]~=nil end,directoryCreate=function()end,
 findFiles=function()return{}end,removeFile=function(_,p)disk[p]=nil end}
local owner=1
local wheel={mesh='live_test_wheel',func='steering',pid=1}
be={getPlayerVehicle=function()return{getID=function()return owner end}end}
core_vehicle_manager={getVehicleData=function()return{vdata={vehicleDirectory='/vehicles/live_test/',props={wheel}}}end}
package.loaded['hotw/editorCamera']={stop=function()end}
package.loaded['hotw/handGizmo']={hide=function()end}
local ik=require('hotw/clipIK');local rig=require('hotw/fullBodyRig')
local actor=require('hotw/animatedActor');actor.fullBodyActive=true
local m=require('hotw/wheelSettings')
local baked,editBakes=0,0;local build,buildEditor=ik.build,ik.buildEditor
ik.build=function(...)baked=baked+1;return build(...)end
ik.buildEditor=function(...)editBakes=editBakes+1;return buildEditor(...)end
local asset=m.activate(wheel.mesh,'/vehicles/live_test/',owner);actor.setAsset(asset)
local beforeWrites,beforeBuilds,beforeReads=writes,baked,reads
local begin=os.clock();local session=m.openEditor('arms');local openMs=(os.clock()-begin)*1000
assert(session.session and m.currentEditorConfig().live)
assert(m.activate(wheel.mesh,'/vehicles/live_test/',owner)==asset)
assert(writes==beforeWrites and baked==beforeBuilds and editBakes==0,'Opening rebaked/wrote an animation')
assert(reads==beforeReads,'Opening reparsed an asset')
local value=deepcopy(session.values);value.arms.bend=-.12;value.arms.natural=false
assert(m.previewArmEditor(session.session,value).success~=false)
for _,side in ipairs({'L','R'})do for _,field in ipairs({'position','rotation'})do
 value[side][field]={.03,-.02,.015}
 local result=m.previewEditor(session.session,value,side,field)
 assert(result.success~=false and not result.rebuilt)
end end
assert(writes==beforeWrites and baked==beforeBuilds and editBakes==0,'Switching editing targets rebaked')
local edited=m.currentEditorConfig();assert(edited.revision>=5)
local spec=rig.prepare(readFile(asset));local work=rig.workspace()
local identity={1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1}
local _,a=rig.pose(spec,49/99,identity,edited,{},0,nil,nil,nil,work)
local hand=spec.names['DRIVER:RIG_HAND_R'];local x=a[hand][4]
value.R.position[1]=value.R.position[1]+.04
assert(m.previewEditor(session.session,value,'R','position').success~=false)
local _,b=rig.pose(spec,49/99,identity,edited,{},0,nil,nil,nil,work)
assert(math.abs(b[hand][4]-x)>.01,'Same-angle editor cache ignored the changed values')
local cancelWrites,cancelBuilds=writes,baked
assert(m.closeEditor(session.session,false).success~=false)
assert(writes==cancelWrites and baked==cancelBuilds,'Cancel rebuilt the original pose')
assert(not actor.hasEditor(),'Cancel retained the live editor descriptor')
assert(m.activate(wheel.mesh,'/vehicles/live_test/',owner)==asset,'Cancel replaced the loaded asset')
assert(m.previewEditor(session.session,value).success==false,'Cancelled lease accepted a late preview')
local nextSession=m.openEditor('hands')
assert(m.closeEditor(nextSession.session,true).success~=false)
assert(baked==beforeBuilds,'Saving an unchanged editor rebuilt the pose')
local saving=m.openEditor('hands');local changed=deepcopy(saving.values)
changed.L.position[1]=.025;assert(m.previewEditor(saving.session,changed).success~=false)
local saveBuilds=baked;assert(m.closeEditor(saving.session,true).success~=false)
assert(baked==saveBuilds,'Saving the live placement must not bake another clip')
assert(disk['/settings/hotw/hands.json'].wheels[wheel.mesh].L.position[1]==.025)
assert(m.currentPoseConfig().live and not actor.hasEditor(),'Saved placement must drive without an editing lease')
local postureStart=os.clock();local postureBuilds=baked
local ownerKey=wheel.mesh..'|/vehicles/live_test/|'..owner
for _,field in ipairs({'elbowWidth','bend','natural'})do
 for _,value in ipairs(field=='natural'and{false,true}or{-.12,.12})do
  local result=m.applyPosture(ownerKey,field,value)
  assert(result.success~=false and not result.dirty)
  assert(disk['/settings/hotw/body.json'].vehicles['/vehicles/live_test/'][field]==value)
 end
end
assert(baked==postureBuilds and editBakes==0,'Posture Apply rebaked an animation')
postureApplyMs=(os.clock()-postureStart)*1000/6
local stale=m.openEditor();owner=2
assert(m.previewEditor(stale.session,changed).success==false,'Vehicle switch retained a stale editor')
assert(m.closeEditor(stale.session,false).success==false)
-- A legacy hands-only actor still needs the original native additive clips.
actor.fullBodyActive=false
package.loaded['hotw/animatedActor']={setAsset=function()end,setPreview=function()end}
local legacy=m.openEditor('hands');assert(legacy.session and not m.currentEditorConfig().live and editBakes==1)
editorOpenMs=openMs

-- Compare live IK against the exact baked LOCAL poses, including fractional
-- frames, both steering directions, changes to either hand and body posture.
local configs={
 {L={position={0,0,0},rotation={0,0,0}},R={position={0,0,0},rotation={0,0,0}},arms={natural=true,bend=.08}},
 {L={position={.025,-.018,.01},rotation={12,-18,24}},R={position={-.015,.02,-.01},rotation={-15,8,-22}},arms={natural=true,bend=-.1}},
 {L={position={.05,.025,-.02},rotation={-5,18,12}},R={position={-.03,-.01,.02},rotation={21,-9,14}},arms={natural=false,bend=.08}}
}
local maxError=0;local samples=0;local legacyMs
-- Switching vehicles now keeps the uncalibrated source model, including when
-- wheel/body profiles differ. It must match a separately baked saved pose.
local existing=rig.prepare(readAsset('/hotw/rigged/driver.dae'))
for _,settings in ipairs(configs)do
 local xml=build(settings);local reference=rig.prepare(xml)
 local live=ik.liveEditor(settings,'L','position')
 local function phase(angle)
  angle=(math.abs(angle)%360)*(angle<0 and -1 or 1)
  local f=angle/360;return math.max(.00001,math.min(.99999,49/99+f*(angle>=0 and 50/99 or 49/99)))
 end
 for _,angle in ipairs({-359.8,-301.3,-245.8,-154.1,-90,-.1,0,.1,61.5,143.2,186.6,265.2,329.7,359.8,460})do
  local _,a=rig.pose(reference,phase(angle),identity)
  local _,b=rig.pose(existing,phase(angle),identity,live,{},angle)
  for i=1,55 do for n=1,16 do
   local e=math.abs(a[i][n]-b[i][n]);maxError=math.max(maxError,e)
   assert(e<.00001,'Live pose differs from the saved clip: '..angle..' bone '..i..' error '..e)
  end end
  samples=samples+1
 end
 for _,side in ipairs({'L','R'})do for _,clip in ipairs({'up','down','lever'})do
  local shift={L={},R={},target={.12,.15,-.22},up={0,0,1}}
  shift[side]={clip=clip,time=.5,duration=1,weight=1}
  if clip=='lever'then shift[side].transition=.65 end
  local idle={enabled=true,phase=.43}
  local _,a=rig.pose(reference,phase(48),identity,nil,nil,48,0,nil,nil,nil,deepcopy(shift),nil,idle)
  local _,b=rig.pose(existing,phase(48),identity,live,{},48,0,nil,nil,nil,deepcopy(shift),nil,idle)
  for i=1,55 do for n=1,16 do
   assert(math.abs(a[i][n]-b[i][n])<.00005,'Shift/idle differs after rebind: '..side..' '..clip..' bone '..i..' error '..math.abs(a[i][n]-b[i][n]))
  end end
 end end
 for _,sizes in ipairs({{body=.85,hands=1.1,feet=.9},{body=1.2,hands=.85,feet=1.1},{body=1,hands=1,feet=1}})do
  local resized=rig.prepare(xml,nil,sizes);rig.resize(existing,sizes)
  local shift={L={},R={clip='lever',time=.5,duration=1,weight=1,transition=.65},target={.12,.15,-.22},up={0,0,1}}
  local _,a=rig.pose(resized,phase(48),identity,nil,nil,48,.05,nil,nil,nil,deepcopy(shift))
  local _,b=rig.pose(existing,phase(48),identity,live,{},48,.05,nil,nil,nil,deepcopy(shift))
  for i=1,55 do for n=1,16 do assert(math.abs(a[i][n]-b[i][n])<.00005,'Resized neutral reference differs after switch')end end
 end
 if not legacyMs then local start=os.clock();buildEditor(settings,'L','position');legacyMs=(os.clock()-start)*1000 end
end
editorSamples=samples;editorMaxError=maxError;legacyBuildMs=legacyMs
''')
print(f"PASS: live editor open {lua.globals().editorOpenMs:.2f} ms; former editor bake {lua.globals().legacyBuildMs:.2f} ms (Lua CPU, warmed assets).")
print(f"PASS: posture Apply {lua.globals().postureApplyMs:.2f} ms average; placement/posture persist without baking or retaining an editor lease.")
print(f"PASS: no asset reads/writes/bakes on open or target changes; cancel reuses asset, save persists, stale leases rejected; {lua.globals().editorSamples} pose comparisons, max error {lua.globals().editorMaxError:.3g}.")
print('PASS: saved vs shared-source poses also match for left/right paddles, lever transitions, idle, and repeated body/hand/foot size changes.')
