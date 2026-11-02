# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Foot editor leases, persistence, unknown surfaces and live pedal binding."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
lua.execute('''
function deepcopy(v) if type(v)~='table' then return v end;local out={};for k,x in pairs(v) do out[k]=deepcopy(x) end;return out end
local files={['/settings/hotw/feet.json']={surfaces={detected={source='preserve'}},pedals={legacy={position={1,2,3}}},custom='keep',poses={other={position={.1,0,0},rotation={0,0,0}}}}}
local writes=0;local failWrite=false
FS={fileExists=function(_,p) return files[p]~=nil end,directoryCreate=function() end,removeFile=function(_,p) files[p]=nil end}
function jsonReadFile(p) return deepcopy(files[p]) end
function jsonWriteFile(p,v) writes=writes+1;if failWrite then files[p]={poses={}} else files[p]=deepcopy(v) end end
function readFile(p) return deepcopy(files[p]) end
function writeFile(p,v) files[p]=deepcopy(v) end
local vector={};vector.__index=vector
function vec3(x,y,z) if type(x)=='table' then x,y,z=x[1],x[2],x[3] end;return setmetatable({x=x or 0,y=y or 0,z=z or 0},vector) end
function vector.__add(a,b) return vec3(a.x+b.x,a.y+b.y,a.z+b.z) end
function vector.__sub(a,b) return vec3(a.x-b.x,a.y-b.y,a.z-b.z) end
function vector.__unm(a) return vec3(-a.x,-a.y,-a.z) end
function vector:squaredLength() return self.x^2+self.y^2+self.z^2 end
local rotation=setmetatable({}, {__mul=function(_,v) return v end})
function rotation:inversed() return self end
function quat() return rotation end
function quatFromDir() return rotation end
package.preload['hotw/pedalGeometry']=function() error('Editing may not load geometry discovery') end
local function native(x,z,value)
  local matrix={getColumn=function(_,i) if i==3 then return vec3(x,-.4,z) end;return vec3(i==0 and 1 or 0,i==1 and 1 or 0,i==2 and 1 or 0) end,toQuatF=function() return {} end}
  return {getLiveTransformWorld=function() return matrix end,getDataValue=function() return value end}
end
local props={native(-.1,.2,0),native(.05,.2,0),native(.2,.2,0)}
local vehicle={getID=function() return 1 end,getPosition=function() return vec3() end,getProp=function(_,id) return props[id] end,getDirectionVector=function() return vec3(0,-1,0) end,getDirectionVectorUp=function() return vec3(0,0,1) end}
local data={vehicleDirectory='/vehicles/custom/',props={{mesh='gas',func='throttle',pid=1},{mesh='brake',func='brake_input',pid=2},{mesh='clutch',func='clutch',pid=3}}}
be={getPlayerVehicle=function() return vehicle end}
core_vehicle_manager={getVehicleData=function() return {vdata=data} end}
local walking=false;gameplay_walk={isWalking=function() return walking end}
local settings=require('hotw/pedalSettings');local targets=require('hotw/pedalTargets')
assert(settings.keyFor({vehicleDirectory='/vehicles/one/'},'gas','throttle')==settings.keyFor({vehicleDirectory='/vehicles/two/'},'gas','throttle'),'A pedal calibration must not depend on the vehicle model')
local function update() return targets.update(vehicle,data,vec3(),rotation,.25) end
local function near(a,b) assert(math.abs(a-b)<1e-7,tostring(a)..' ~= '..tostring(b)) end
local state=settings.state();assert(state.available and #state.pedals==3 and not state.pedals[1].automatic)
assert(update().R.mesh=='gas' and update().L.mesh=='clutch','Unknown animated props should work before calibration')
local opened=settings.openEditor();local id=opened.session;local values=deepcopy(opened.values)
assert(id and update().R.mesh=='gas','Unknown real props must be editable without a measured surface')
values.brake.position={.02,.03,.04};values.brake.rotation={15,20,-30}
assert(settings.previewEditor(id,values,'brake').success)
local start=targets.update(vehicle,data,vec3(),rotation,0).pads.brake
near(start.position[1],.05)
local eased=targets.update(vehicle,data,vec3(),rotation,.03).pads.brake
assert(eased.position[1]<.05 and eased.position[1]>.03,'Editor must interpolate the requested offset')
-- Prop movement stays exact while its local calibration offset eases.
props[2]=native(.05,.1,1)
local moving=targets.update(vehicle,data,vec3(),rotation,0).pads.brake
near(moving.position[3]-eased.position[3],-.1)
props[2]=native(.05,.2,0)
local paused=targets.update(vehicle,data,vec3(),rotation,0,.25)
assert(paused.R.mesh=='brake','Paused menu must finish its pedal selection using real time')
near(paused.R.position[1],.03)
local pose=update();assert(pose.R.mesh=='brake','Editor must hold the released brake')
-- The direct prop stance keeps the existing 80-degree pitch limit. Offsets
-- are saved in that contact frame; the UI separately exposes cabin axes.
local dy=-.03*math.cos(math.rad(80))+.04*math.sin(math.rad(80))
local dz=.03*math.sin(math.rad(80))+.04*math.cos(math.rad(80))
near(pose.R.position[1],.05-.02);near(pose.R.position[2],-.4+dy);near(pose.R.position[3],.2+dz)
props[2]=native(.05,.1,1);near(update().R.position[3],.1+dz)
assert(writes==0,'Opening and dragging must not write files')
assert(settings.closeEditor(id,true).success)
local doc=files['/settings/hotw/feet.json'];assert(doc.custom=='keep' and doc.pedals.legacy and doc.poses.other)
local key=settings.keyFor(data,'brake','brake');assert(doc.poses[key].contact and doc.poses[key].rotation[3]==-30)
assert(not doc.poses[settings.keyFor(data,'gas','throttle')],'Untouched pedals must remain unsaved')
assert(update().R.mesh=='brake' and update().L.mesh=='clutch','Saved unknown contact must work outside editor')
targets.reset();settings.clear();near(update().R.position[3],.1+dz)
local reopened=settings.openEditor();values=deepcopy(reopened.values);values.brake.position[1]=.3
assert(settings.previewEditor(reopened.session,values,'brake').success)
assert(settings.closeEditor(reopened.session,false).success);near(update().R.position[1],.03)
assert(not settings.previewEditor(id,values,'brake').success,'Stale callbacks must not edit new sessions')
local oldMenu=settings.openEditor();values=deepcopy(oldMenu.values);values.brake.position[1]=.09
assert(settings.previewEditor(oldMenu.session,values,'brake').success)
local newMenu=settings.openEditor();near(newMenu.values.brake.position[1],.02)
assert(settings.closeEditor(oldMenu.session,false).success and settings.selected(),'Closing an old menu must not close the new lease')
assert(settings.closeEditor(newMenu.session,false).success)
local reset=settings.openEditor();assert(settings.resetEditor(reset.session,'brake').success)
near(update().R.position[3],.1);assert(settings.closeEditor(reset.session,false).success);near(update().R.position[3],.1+dz)
local invalid=settings.openEditor();values=deepcopy(invalid.values);values.brake.rotation[1]=0/0
assert(not settings.previewEditor(invalid.session,values,'brake').success)
values=deepcopy(invalid.values);values.brake.position[1]=.04
assert(settings.previewEditor(invalid.session,values,'brake').success)
failWrite=true;assert(not settings.closeEditor(invalid.session,true).success)
assert(settings.selected()=='brake' and files['/settings/hotw/feet.json'].poses[key].position[1]==.02,'Failed save must keep the draft and restore the file')
failWrite=false;assert(settings.closeEditor(invalid.session,false).success)
props[2]=native(.05,0/0,1);assert(not update().pads.brake,'Invalid native transforms must not drive the foot')
props[2]=native(.05,.1,1)
local changed=settings.openEditor();data.props[2].mesh='replacement';targets.reset();update()
assert(not settings.selected() and not settings.previewEditor(changed.session,changed.values,'brake').success,'Part changes must expire the lease')
local noClutch=settings.openEditor();walking=true;assert(not settings.state().available and not settings.selected());walking=false
data.props[3]=nil;targets.reset()
local absent=settings.state();assert(#absent.pedals==3 and absent.pedals[3].resting,'Absent clutch needs an editable resting foot')
assert(not update().hasClutch and not update().L,'Resting reference must not create a physical clutch target')
local before=writes;for i=1,100 do update() end;assert(writes==before,'Rendering may not save settings')
-- Bundled/explicit contacts use the heel stance in driving and keep exactly the
-- same pose on opening a zero-offset editor. Existing saved poses stay absolute.
data.props[1].hotwPedalContact={position={0,0,-.2},normal={0,1,0},forward={0,0,1}}
data.props[2].hotwPedalContact=deepcopy(data.props[1].hotwPedalContact)
targets.reset();settings.clear();props[2]=native(.05,.2,0)
local automatic=update();local opened=settings.openEditor()
local editing=update()
for _,field in ipairs({'position','normal','forward'}) do for axis=1,3 do near(editing.R[field][axis],automatic.R[field][axis]) end end
assert(settings.closeEditor(opened.session,false).success)
local saved=settings.openEditor();local values=deepcopy(saved.values)
values.brake.rotation={10,-15,20};values.brake.position={.02,0,0}
settings.previewEditor(saved.session,values,'brake')
local preview=update().pads.brake
assert(settings.closeEditor(saved.session,true).success)
local persisted=update().pads.brake
for _,field in ipairs({'position','normal','forward'}) do for axis=1,3 do near(preview[field][axis],persisted[field][axis]) end end
local reset=settings.openEditor();settings.resetEditor(reset.session,'brake')
local restored=update().pads.brake;settings.closeEditor(reset.session,false)
local reference=targets.editorProps(vehicle,data).brake.poseContact
near(restored.forward[1],reference.forward[1]);near(restored.forward[2],reference.forward[2]);near(restored.forward[3],reference.forward[3])

-- Preserve profiles saved by the interim shared-key builds without migrating
-- or rewriting the player's settings during this rollback.
local beforeCompatibility=writes
local legacyKey=settings.keyFor(data,'replacement','brake')
files['/settings/hotw/feet.json'].poses[legacyKey]=nil
files['/settings/hotw/feet.json'].poses['replacement::brake']={position={.07,0,0},rotation={0,0,0},contact={position={0,0,-.2},normal={0,1,0},forward={0,0,1}}}
settings.clear();near(settings.calibration(legacyKey).position[1],.07)
near(settings.state().values.brake.position[1],.07)
files['/settings/hotw/feet.json'].poses[legacyKey]={position={.09,0,0},rotation={0,0,0}}
settings.clear();near(settings.calibration(legacyKey).position[1],.09)
assert(writes==beforeCompatibility,'Reading interim settings may not write or migrate them')
assert(files['/settings/hotw/feet.json'].surfaces.detected.source=='preserve','Manual editor erased detected pedal settings')

-- Release calibrations must work with no personal entry, without writing to
-- settings. Personal values override them; Reset previews the included pose.
local bundled={position={.01,-.02,.03},rotation={12,-7,9},contact={position={0,0,-.2},normal={0,1,0},forward={0,0,1}}}
files['/hotw/feetDefaults.json']={schema=1,calibrations={[legacyKey]=bundled}}
files['/settings/hotw/feet.json'].poses[legacyKey]=nil
files['/settings/hotw/feet.json'].poses['replacement::brake']=nil
settings.clear();near(settings.calibration(legacyKey).position[1],.01)
local included=settings.state();assert(included.hasDefaultConfiguration and not included.hasSavedConfiguration)
near(included.values.brake.rotation[1],12)
local personal=deepcopy(bundled);personal.position[1]=.08
files['/settings/hotw/feet.json'].poses[legacyKey]=personal
settings.clear();near(settings.calibration(legacyKey).position[1],.08)
assert(settings.state().hasSavedConfiguration)
local edit=settings.openEditor();assert(settings.resetEditor(edit.session,'brake').success)
near(settings.calibration(legacyKey).position[1],.01)
assert(settings.closeEditor(edit.session,false).success)
near(settings.calibration(legacyKey).position[1],.08)
assert(writes==beforeCompatibility,'Bundled load, preview and cancel may not write personal settings')
-- No pedal props: both feet remain editable and persist by vehicle, not by
-- a made-up shared pedal mesh. Switching to another vehicle isolates them.
data.props={};targets.reset();settings.clear()
local noPedals=settings.state();assert(noPedals.available and #noPedals.pedals==2)
assert(noPedals.pedals[1].resting and noPedals.pedals[2].resting)
local edit=settings.openEditor();local value=deepcopy(edit.values)
value.clutch.position={.04,.03,-.02};value.throttle.rotation={15,-10,20}
assert(settings.previewEditor(edit.session,value,'clutch').success)
local rest=settings.calibration(targets.editorProps(vehicle,data).clutch.key)
near(rest.position[1],.04);assert(not update().hasClutch and not update().R)
local matrix={1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1}
local moved=targets.adjustRest(matrix,matrix,rest)
near(moved[4],.04);near(moved[8],.03);near(moved[12],-.02)
local axes={1,0,0,0,0,1,0,-1,0};local moved=targets.adjustRest(matrix,matrix,rest,axes)
near(moved[4],.04);near(moved[8],-.02);near(moved[12],-.03)
assert(settings.closeEditor(edit.session,true).success)
targets.reset();settings.clear();near(settings.state().values.clutch.position[1],.04)
data={vehicleDirectory='/vehicles/other/',props={}};targets.reset();near(settings.state().values.clutch.position[1],0)
data={vehicleDirectory='/vehicles/custom/',props={}};targets.reset();near(settings.state().values.clutch.position[1],.04)
local cancel=settings.openEditor();local value=deepcopy(cancel.values);value.clutch.position[1]=.2
settings.previewEditor(cancel.session,value,'clutch');settings.closeEditor(cancel.session,false)
near(settings.state().values.clutch.position[1],.04)
''')
print('PASS: live offsets/rotation, unknown pedal editing, save/reload/cancel/reset, failed-save recovery, bundled defaults and personal priority.')
