# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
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
local vehicle=1;local car="/vehicles/test/"
be={getPlayerVehicle=function() return {getID=function() return vehicle end} end}
core_vehicle_manager={getVehicleData=function() return {vdata={vehicleDirectory=car,props={wheel}}} end}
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
local beforeSwitch=builds
vehicle=99; wheel.partOrigin='another_vehicle_slot'; assert(m.state().key==key,'Identity must not depend on vehicle or its slot ID')
assert(m.state().hasSavedConfiguration==true,'A shared wheel keeps its saved status across vehicles')
m.activate(key); local b=builds; m.activate(key); assert(builds==b,'No rebake during render')
assert(builds==beforeSwitch,'Identical calibrated pose rebuilt on vehicle switch')
local saved=disk['/settings/hotw/hands.json']; assert(saved.wheels[key].R.rotation[3]==5)
wheel.partOrigin='other_wheel'; wheel.mesh='other_mesh'
local other=m.state(); assert(other.key~=key and other.values.L.position[1]==0)
assert(other.hasSavedConfiguration==false,'Another wheel must not inherit configured status')
assert(not m.apply(key,cfg,true).success,'Reject stale menu')
local bad=deepcopy(cfg); bad.L.position[1]=math.huge
assert(not m.apply(other.key,bad,true).success)
assert(not disk['/settings/hotw/hands.json'].wheels[other.key])
assert(m.apply(other.key,cfg,true).success)
assert(disk['/settings/hotw/hands.json'].wheels[key],'Keep other wheel profiles')
-- A drag prepares one clip; pointer updates never bake or save.
assert(m.beginDrag(other.key,'L','position',1).success)
local startBuilds=builds
for i=1,50 do assert(m.moveDrag(other.key,.021+i*.00001).success) end
assert(builds==startBuilds,'Mouse move must not rebuild the model')
assert(disk['/settings/hotw/hands.json'].wheels[other.key].L.position[1]==.02)
assert(m.endDrag(other.key).success and builds==startBuilds+1)
-- Simulate extension/session restart, then a different vehicle with the same wheel.
require('hotw/calibrationFiles').clear();package.loaded['hotw/wheelSettings']=nil; m=require('hotw/wheelSettings')
wheel.partOrigin='shared_wheel'; wheel.mesh='wheel_mesh'
assert(m.state().values.L.position[1]==.02,'Restore saved values')
assert(m.restore(key).success and m.state().values.L.position[1]==0)
assert(disk['/settings/hotw/hands.json'].wheels[key].L.position[1]==.02,'Preview reset must not overwrite saved profile')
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
assert(disk['/settings/hotw/hands.json'].wheels[key].L.position[1]==.02)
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
local next=m.openEditor('arms'); assert(next.session~=opened.session)
local stopped=cameraStops
m.previewEditor(next.session,value)
value.arms.elbowWidth=.15
m.previewArmEditor(next.session,value)
m.closeEditor(opened.session,false)
assert(cameraStops==stopped,'An old menu cannot release the current camera')
assert(m.state().values.L.position[1]==.034,'Old unmount cannot discard the new editor')
assert(m.closeEditor(next.session,true).success)
assert(disk['/settings/hotw/body.json'].vehicles['/vehicles/test/'].elbowWidth==.15)
assert(not disk['/settings/hotw/hands.json'].wheels[key].arms,'Hands file must not contain body settings')
local widthSession=m.openEditor('arms')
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
disk['/hotw/handsDefaults.json']={bundled_wheel=deepcopy(base),another_bundled=deepcopy(base)}
require('hotw/calibrationFiles').clear();package.loaded['hotw/wheelSettings']=nil; m=require('hotw/wheelSettings')
local fresh=m.state()
assert(fresh.values.L.position[1]==.04 and fresh.hasDefaultConfiguration and not fresh.hasSavedConfiguration)
assert(not disk['/settings/hotw/hands.json'],'Reading bundled defaults must not create a personal file')
local personal=deepcopy(fresh.values); personal.L.position[1]=.09
assert(m.apply(fresh.key,personal,true).success)
assert(not disk['/settings/hotw/hands.json'].wheels.another_bundled,'Save only the customized wheel, never copy all bundled defaults')
local bundledDisk=deepcopy(disk['/hotw/handsDefaults.json'])
assert(m.restore(fresh.key).success and m.state().values.L.position[1]==.04,'Reset previews the mod default')
assert(disk['/settings/hotw/hands.json'].wheels.bundled_wheel.L.position[1]==.09,'Reset does not save automatically')
assert(disk['/hotw/handsDefaults.json'].bundled_wheel.L.position[1]==bundledDisk.bundled_wheel.L.position[1],'Player changes never write the bundled defaults')
-- Simulate a ZIP update: new/revised defaults arrive; the override wins.
disk['/hotw/handsDefaults.json'].bundled_wheel.L.position[1]=.06
disk['/hotw/handsDefaults.json'].another_bundled.L.position[1]=.07
disk['/hotw/handsDefaults.json'].new_bundled=deepcopy(base)
require('hotw/calibrationFiles').clear();package.loaded['hotw/wheelSettings']=nil; m=require('hotw/wheelSettings')
assert(m.state().values.L.position[1]==.09 and m.state().hasSavedConfiguration,'Personal override survives a ZIP update')
wheel.mesh='another_bundled'
assert(m.state().values.L.position[1]==.07 and not m.state().hasSavedConfiguration,'Uncustomized wheels receive updated defaults')
wheel.mesh='new_bundled'; assert(m.state().values.L.position[1]==.04,'New defaults require no settings-file update')
wheel.mesh='unknown_wheel'; assert(m.state().values.L.position[1]==0 and not m.state().hasDefaultConfiguration)
-- Existing settings still migrate to the shared mesh identity over ZIP defaults.
disk['/settings/hotw/hands.json']=nil;disk['/settings/hotw/wheels.json']={schema=1,wheels={['old_vehicle::bundled_wheel']=personal}}
require('hotw/calibrationFiles').clear();package.loaded['hotw/wheelSettings']=nil; m=require('hotw/wheelSettings'); wheel.mesh='bundled_wheel'
assert(m.state().values.L.position[1]==.09 and m.state().hasSavedConfiguration,'Legacy personal settings retain priority')

-- Body belongs to the model even when the wheel changes; a shared wheel's
-- hand poses must not carry a body adjustment into a different model.
local bodySession=m.openEditor('arms');local adjusted=deepcopy(m.state().values)
adjusted.arms.position={.1,-.05,-.12};adjusted.arms.elbowWidth=.07
local handsBefore=deepcopy(disk['/settings/hotw/hands.json'])
assert(m.previewArmEditor(bodySession.session,adjusted).success~=false)
assert(m.closeEditor(bodySession.session,true).success)
assert(require('hotw/calibrationFiles').same(handsBefore,disk['/settings/hotw/hands.json']))
wheel.mesh='another_bundled';m.activate(wheel.mesh)
assert(m.currentValues().arms.position[3]==-.12,'Changing the wheel lost the body pose')
car='/vehicles/second/';m.activate(wheel.mesh)
assert(m.currentValues().arms.position[3]==0,'A shared wheel carried the first car body pose')
wheel.mesh='bundled_wheel';m.activate(wheel.mesh)
assert(m.currentValues().L.position[1]==.09,'Shared wheel lost its hand calibration')
local second=m.openEditor('arms');adjusted=deepcopy(m.state().values);adjusted.arms.position[3]=-.03
m.previewArmEditor(second.session,adjusted);assert(m.closeEditor(second.session,true).success)
car='/vehicles/test/';m.activate(wheel.mesh)
assert(m.currentValues().arms.position[3]==-.12,'Saving the second car changed the first car')
local bodyBefore=deepcopy(disk['/settings/hotw/body.json'])
local handSession=m.openEditor('hands');adjusted=deepcopy(m.state().values);adjusted.L.position[1]=.075
m.previewEditor(handSession.session,adjusted,'L','position');assert(m.closeEditor(handSession.session,true).success)
assert(require('hotw/calibrationFiles').same(bodyBefore,disk['/settings/hotw/body.json']),'Hands Save rewrote body')
local stale=m.openEditor('arms');car='/vehicles/second/'
assert(not m.previewArmEditor(stale.session,adjusted).success,'Same wheel on another car retained the body editor lease')
assert(not m.closeEditor(stale.session,true).success,'Stale body save was accepted')

-- Posture works without opening the grid and saves only this vehicle's body.
car='/vehicles/test/';m.activate(wheel.mesh)
local state=m.state();local owner=state.key..'|'..state.vehicleKey..'|'..state.vehicleId
local hands=deepcopy(disk['/settings/hotw/hands.json']);local position=deepcopy(state.values.arms.position)
assert(m.applyPosture(owner,'elbowWidth',.12).success)
assert(m.state().values.arms.elbowWidth==.12)
assert(require('hotw/calibrationFiles').same(hands,disk['/settings/hotw/hands.json']))
assert(m.state().values.arms.position[3]==position[3])
assert(not m.applyPosture('stale','bend',.1).success)
assert(not m.applyPosture(owner,'position',{0,0,0}).success)
local edit=m.openEditor('arms');local changed=deepcopy(m.state().values);changed.arms.position[3]=-.25
m.previewArmEditor(edit.session,changed)
assert(m.applyPosture(owner,'elbowWidth',.19).success~=false)
assert(disk['/settings/hotw/body.json'].vehicles[car].elbowWidth==.12,'A posture preview saved a grid edit')
assert(m.closeEditor(edit.session,false).values.arms.elbowWidth==.12)
assert(m.state().values.arms.position[3]==position[3])
car='/vehicles/second/';assert(not m.applyPosture(owner,'natural',false).success)
-- Leg reach belongs to the body/vehicle, never to a shared wheel or global UI.
car='/vehicles/test/';m.activate(wheel.mesh)
state=m.state();owner=state.key..'|'..state.vehicleKey..'|'..state.vehicleId
for _,amount in ipairs({.8,.2,1,0,.65})do
 assert(m.applyPosture(owner,'legExtension',amount).success)
 assert(m.currentValues().arms.legExtension==amount)
end
assert(require('hotw/calibrationFiles').same(hands,disk['/settings/hotw/hands.json']),'Leg extension changed wheel settings')
car='/vehicles/second/';m.activate(wheel.mesh)
assert(m.currentValues().arms.legExtension==0,'Shared wheel carried another vehicle leg extension')
state=m.state();local secondOwner=state.key..'|'..state.vehicleKey..'|'..state.vehicleId
assert(m.applyPosture(secondOwner,'legExtension',.15).success)
car='/vehicles/test/';m.activate(wheel.mesh);assert(m.currentValues().arms.legExtension==.65)
local legEdit=m.openEditor('arms');assert(m.applyPosture(owner,'legExtension',.9).success~=false)
assert(disk['/settings/hotw/body.json'].vehicles[car].legExtension==.65,'Preview saved leg extension')
assert(m.closeEditor(legEdit.session,false).values.arms.legExtension==.65)
for _,amount in ipairs({-1,.001/0,0/0,1.01,'invalid'})do assert(not m.applyPosture(owner,'legExtension',amount).success)end

-- Unknown wheels retain the unadjusted pose, without cross-wheel references.
local originalHelper=package.loaded['hotw/handDefaults']
package.loaded['hotw/handDefaults']={wheel=function()error('Geometry discovery is forbidden')end,clear=function()error('No geometry cache')end}
local fallback=deepcopy(base);fallback.L.position[1]=.031
fallback.R.position[3]=-.045
disk['/hotw/handsDefaults.json']={wheels={etkc_steer=fallback,bundled_auto=deepcopy(base)}}
require('hotw/calibrationFiles').clear();package.loaded['hotw/wheelSettings']=nil;m=require('hotw/wheelSettings')
wheel.mesh='unknown_auto'
local before=deepcopy(disk['/settings/hotw/hands.json'])
assert(m.state().values.L.position[1]==0 and not m.state().hasDefaultConfiguration)
m.activate(wheel.mesh)
local count=builds
for i=1,120 do m.activate(wheel.mesh)end
assert(m.currentValues().L.position[1]==0 and builds==count,'Unadjusted pose rebuilt during rendering')
assert(require('hotw/calibrationFiles').same(before,disk['/settings/hotw/hands.json']),'Fallback wrote player calibration')
local session=m.openEditor('hands');local manual=deepcopy(m.state().values);manual.L.position[1]=.081;manual.L.closure=.6;manual.R.closure=-.4
assert(m.previewEditor(session.session,manual).success~=false)
m.activate(wheel.mesh);assert(m.currentValues().L.position[1]==.081,'Default replaced editor adjustment')
assert(m.closeEditor(session.session,true).success)
local saved=deepcopy(disk['/settings/hotw/hands.json'].wheels.unknown_auto)
assert(saved.L.closure==.6 and saved.R.closure==-.4,'Hand closure not saved per hand')
vehicle=vehicle+1;m.activate(wheel.mesh)
assert(m.currentValues().L.closure==.6,'Hand closure lost on vehicle switch')
assert(m.restore(wheel.mesh).values.L.position[1]==0,'Restore borrowed another wheel calibration')
assert(m.currentValues().L.closure==0,'Reset did not restore default closure')
assert(disk['/settings/hotw/hands.json'].wheels.unknown_auto.L.closure==.6,'Reset rewrote the save without Save')
for _,amount in ipairs({0/0,math.huge,1.01,-1.01,'invalid'})do
 local bad=deepcopy(manual);bad.L.closure=amount
 assert(not m.apply(wheel.mesh,bad,false).success,'Invalid closure accepted')
end
wheel.mesh='bundled_auto';m.activate(wheel.mesh)
assert(m.currentValues().L.position[1]==base.L.position[1],'K-Series replaced shipped calibration')
package.loaded['hotw/handDefaults']=originalHelper
''')
print('PASS: bundled defaults, fresh install, personal overrides, ZIP updates, reset, legacy migration, wheel identity, persistence and editor leases.')
print('PASS: unconfigured wheel without ETK reference, no geometry calls/rebuilds, per-hand closure persistence, reset, bounds and preset/user precedence.')
