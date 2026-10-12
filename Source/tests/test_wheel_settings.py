"""Wheel identity, storage, validation and switching; no game/filesystem mutation."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
lua.execute(r'''
function deepcopy(t) if type(t)~='table' then return t end local r={} for k,v in pairs(t) do r[k]=deepcopy(v) end return r end
local disk={}
function jsonReadFile(p) return deepcopy(disk[p]) end
function jsonWriteFile(p,v)
 disk[p]=deepcopy(v)
 local function round(t)
  if type(t)~='table' then return end
  for key,value in pairs(t) do
   if type(value)=='number' then t[key]=tonumber(string.format('%.7g',value)) else round(value) end
  end
 end
 round(disk[p])
end
function readFile(p) return disk[p] end
function writeFile(p,v) disk[p]=v end
FS={directoryCreate=function() end,
 findFiles=function(_,folder) local r={} for p in pairs(disk) do if p:sub(1,#folder)==folder then r[#r+1]=p end end return r end,
 removeFile=function(_,p) disk[p]=nil end}
local wheel={func='steering',pid=1,partOrigin='shared_wheel',mesh='wheel_mesh'}
local vehicle=1
be={getPlayerVehicle=function() return {getID=function() return vehicle end} end}
core_vehicle_manager={getVehicleData=function() return {vdata={props={wheel}}} end}
local builds=0
package.loaded['hotw/clipIK']={
 build=function(c) builds=builds+1; return '<dae>'..builds..'</dae>',{maxReachError=0} end,
 buildEditor=function(c,side,field)
  builds=builds+1
  return '<editor>'..builds..'</editor>',{maxReachError=0},{base='hotw_all',steering={name='hotw_steer',start=0,finish=99,neutral=49},clips={{axis=1,min=-.5,max=.5},{axis=2,min=-.5,max=.5},{axis=3,min=-.5,max=.5}},side=side,field=field}
 end,
 rotateSettings=function(v) return v end
}
local selected
local cameraStarts,cameraStops=0,0
package.loaded['hotw/editorCamera']={start=function() cameraStarts=cameraStarts+1 end,stop=function() cameraStops=cameraStops+1 end}
package.loaded['hotw/animatedActor']={setAsset=function(a) selected=a end,setPreview=function() end,hasEditor=function() return true end,setEditorValues=function() editorMoves=(editorMoves or 0)+1 end}
package.loaded['hotw/handGizmo']={hide=function() end,worldAxis=function(axis) local v={0,0,0}; v[axis]=1; return v end}
local m=require('hotw/wheelSettings')
local initial=m.state(); assert(initial.available)
assert(m.validate(initial.values).arms.elbowWidth==0,'Old profiles retain their original pose')
assert(initial.hasSavedConfiguration==false,'An uncalibrated wheel reports no saved configuration')
local key=initial.key
local cfg=deepcopy(initial.values); cfg.L.position[1]=.02; cfg.R.position[2]=-.07300000000000001; cfg.R.rotation[3]=5
assert(m.apply(key,cfg,true).success)
assert(m.state().hasSavedConfiguration==true,'Save immediately updates the configured status')
assert(m.state().values.L.position[1]==.02)
vehicle=99; wheel.partOrigin='another_vehicle_slot'; assert(m.state().key==key,'Identity must not depend on vehicle or its slot ID')
assert(m.state().hasSavedConfiguration==true,'A shared wheel keeps its saved status across vehicles')
local b=builds; m.activate(key); m.activate(key); assert(builds==b,'No rebake during render')
local saved=disk['/settings/hotw/wheels.json']; assert(saved.wheels[key].R.rotation[3]==5)
wheel.partOrigin='other_wheel'; wheel.mesh='other_mesh'
local other=m.state(); assert(other.key~=key and other.values.L.position[1]==0)
assert(other.hasSavedConfiguration==false,'Another wheel must not inherit configured status')
assert(not m.apply(key,cfg,true).success,'Reject stale menu')
local bad=deepcopy(cfg); bad.L.position[1]=math.huge
assert(not m.apply(other.key,bad,true).success)
assert(not disk['/settings/hotw/wheels.json'].wheels[other.key])
assert(m.apply(other.key,cfg,true).success)
assert(disk['/settings/hotw/wheels.json'].wheels[key],'Keep other wheel profiles')
-- A drag prepares one clip; pointer updates never bake or save.
assert(m.beginDrag(other.key,'L','position',1).success)
local startBuilds=builds
for i=1,50 do assert(m.moveDrag(other.key,.021+i*.00001).success) end
assert(builds==startBuilds,'Mouse move must not rebuild the model')
assert(disk['/settings/hotw/wheels.json'].wheels[other.key].L.position[1]==.02)
assert(m.endDrag(other.key).success and builds==startBuilds+1)
-- Simulate extension/session restart, then a different vehicle with the same wheel.
package.loaded['hotw/wheelSettings']=nil; m=require('hotw/wheelSettings')
wheel.partOrigin='shared_wheel'; wheel.mesh='wheel_mesh'
assert(m.state().values.L.position[1]==.02,'Restore saved values')
assert(m.restore(key).success and m.state().values.L.position[1]==0)
assert(disk['/settings/hotw/wheels.json'].wheels[key].L.position[1]==.02,'Preview reset must not overwrite saved profile')
-- Editor leases and complete three-axis targets (not a locked-axis drag).
local opened=m.openEditor(); assert(opened.session)
assert(m.setEditorView(opened.session,'side').success and cameraStarts==1)
gameplay_walk={isWalking=function() return true end}
assert(not m.state().available and not m.setEditorView(opened.session,'top').success)
gameplay_walk=nil
local live=deepcopy(opened.values); local liveBuilds=builds
for i=1,50 do live.L.position[1]=i*.0001; m.previewEditor(opened.session,live,'L','position') end
if builds~=liveBuilds or editorMoves~=50 then error('Menu pointer updates must only scrub native threads: '..tostring(builds)..'/'..tostring(liveBuilds)..' moves='..tostring(editorMoves)) end
local value=deepcopy(opened.values); value.L.position={.034,.015,-.019}; value.R.rotation={12,-8,21}
local preview=m.previewEditor(opened.session,value,'L','position')
assert(preview.values.L.position[1]==.034 and preview.values.L.position[3]==-.019)
assert(disk['/settings/hotw/wheels.json'].wheels[key].L.position[1]==.02)
local n=builds; m.previewEditor(opened.session,value); assert(builds==n,'Identical targets must not rebuild')
local aligned=deepcopy(value); aligned.arms.position={.03,-.02,.01}; aligned.arms.rotation={3,-4,7}
local armBuilds=builds; local armPreview=m.previewArmEditor(opened.session,aligned)
assert(armPreview.values and builds==armBuilds,'Arm mesh alignment must update without rebuilding the rig')
for _,width in ipairs({-.25,-.1,0,.05,.15,.25}) do
  aligned.arms.elbowWidth=width
  local spread=m.previewArmEditor(opened.session,aligned)
  assert(spread.success~=false and spread.values.arms.elbowWidth==width and not spread.rebuilt and builds==armBuilds,'Elbow width must update without rebuilding')
  assert(m.state().dirty,'Elbow width must participate in dirty tracking')
end
for _,width in ipairs({-.251,.251,math.huge,0/0,'bad'}) do
  aligned.arms.elbowWidth=width
  assert(m.previewArmEditor(opened.session,aligned).success==false,'Reject invalid width without changing the active pose')
end
aligned.arms.elbowWidth=.12
aligned.arms.bend=.12; m.previewArmEditor(opened.session,aligned)
assert(builds==armBuilds+1,'Natural elbow changes must rebuild the IK animation once')
aligned.arms.bend=-.15; local negative=m.previewArmEditor(opened.session,aligned)
assert(negative.values.arms.bend==-.15 and builds==armBuilds+2,'Negative elbow bend is accepted and rebuilds once')
aligned.arms.bend=-.26; assert(m.previewArmEditor(opened.session,aligned).success==false,'Reject negative bend outside the range')
assert(m.closeEditor(opened.session,false).success)
assert(not m.previewEditor(opened.session,value).success,'Closed menu rejects delayed callbacks')
assert(not m.setEditorView(opened.session,'top').success and cameraStarts==1,'Closed menu cannot move the camera')
assert(m.state().values.L.position[1]==.02,'Close discards changes')
assert(m.state().values.arms.elbowWidth==0,'Cancel restores the original width')
local next=m.openEditor(); assert(next.session~=opened.session)
local stopped=cameraStops
m.previewEditor(next.session,value)
value.arms.elbowWidth=.15
m.previewArmEditor(next.session,value)
m.closeEditor(opened.session,false)
assert(cameraStops==stopped,'An old menu cannot release the current camera')
assert(m.state().values.L.position[1]==.034,'Old unmount cannot discard the new editor')
assert(m.closeEditor(next.session,true).success)
assert(disk['/settings/hotw/wheels.json'].wheels[key].L.position[3]==-.019)
assert(disk['/settings/hotw/wheels.json'].wheels[key].arms.elbowWidth==.15,'Save persists width per wheel')
local widthSession=m.openEditor()
local widthOnly=deepcopy(m.state().values); local widthBuilds=builds
widthOnly.arms.elbowWidth=.16
local widthDirty=m.previewArmEditor(widthSession.session,widthOnly)
assert(widthDirty.dirty and builds==widthBuilds,'A width-only change is dirty without a rebuild')
assert(m.resetArmEditor(widthSession.session).values.arms.elbowWidth==0,'Reset restores the bundled width')
assert(m.closeEditor(widthSession.session,false).values.arms.elbowWidth==.15,'Cancel after Reset keeps the personal width')
local session=m.openEditor(); wheel.mesh='different_wheel'
assert(not m.previewEditor(session.session,value).success,'Vehicle/wheel changes invalidate writes')
m.closeEditor(session.session,false)
-- A fresh install uses the ZIP without creating the player's settings file.
disk={}; wheel.mesh='bundled_wheel'
local base=deepcopy(cfg); base.L.position[1]=.04
disk['/hotw/wheelDefaults.json']={bundled_wheel=deepcopy(base),another_bundled=deepcopy(base)}
package.loaded['hotw/wheelSettings']=nil; m=require('hotw/wheelSettings')
local fresh=m.state()
assert(fresh.values.L.position[1]==.04 and fresh.hasDefaultConfiguration and not fresh.hasSavedConfiguration)
assert(not disk['/settings/hotw/wheels.json'],'Reading bundled defaults must not create a personal file')
local personal=deepcopy(fresh.values); personal.L.position[1]=.09
assert(m.apply(fresh.key,personal,true).success)
assert(not disk['/settings/hotw/wheels.json'].wheels.another_bundled,'Save only the customized wheel, never copy all bundled defaults')
local bundledDisk=deepcopy(disk['/hotw/wheelDefaults.json'])
assert(m.restore(fresh.key).success and m.state().values.L.position[1]==.04,'Reset previews the mod default')
assert(disk['/settings/hotw/wheels.json'].wheels.bundled_wheel.L.position[1]==.09,'Reset does not save automatically')
assert(disk['/hotw/wheelDefaults.json'].bundled_wheel.L.position[1]==bundledDisk.bundled_wheel.L.position[1],'Player changes never write the bundled defaults')
-- Simulate a ZIP update: new/revised defaults arrive; the override wins.
disk['/hotw/wheelDefaults.json'].bundled_wheel.L.position[1]=.06
disk['/hotw/wheelDefaults.json'].another_bundled.L.position[1]=.07
disk['/hotw/wheelDefaults.json'].new_bundled=deepcopy(base)
package.loaded['hotw/wheelSettings']=nil; m=require('hotw/wheelSettings')
assert(m.state().values.L.position[1]==.09 and m.state().hasSavedConfiguration,'Personal override survives a ZIP update')
wheel.mesh='another_bundled'
assert(m.state().values.L.position[1]==.07 and not m.state().hasSavedConfiguration,'Uncustomized wheels receive updated defaults')
wheel.mesh='new_bundled'; assert(m.state().values.L.position[1]==.04,'New defaults require no settings-file update')
wheel.mesh='unknown_wheel'; assert(m.state().values.L.position[1]==0 and not m.state().hasDefaultConfiguration)
-- Existing settings still migrate to the shared mesh identity over ZIP defaults.
disk['/settings/hotw/wheels.json']={schema=1,wheels={['old_vehicle::bundled_wheel']=personal}}
package.loaded['hotw/wheelSettings']=nil; m=require('hotw/wheelSettings'); wheel.mesh='bundled_wheel'
assert(m.state().values.L.position[1]==.09 and m.state().hasSavedConfiguration,'Legacy personal settings retain priority')
''')
print('PASS: bundled defaults, fresh install, personal overrides, ZIP updates, reset, legacy migration, wheel identity, persistence and editor leases.')
