# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Passenger geometry, seat motion, persistence, eligibility and lifecycle."""
from pathlib import Path
import json,sys
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
def table(v):
    if isinstance(v,dict):return lua.table_from({k:table(x)for k,x in v.items()})
    if isinstance(v,list):return lua.table_from([table(x)for x in v])
    return v
def read(p):
    f=root/'mod'/p.lstrip('/')
    return f.read_text()if f.exists()else None
lua.globals().readFile=read
lua.globals().jsonReadFile=lambda p:table(json.loads(read(p)))if read(p)else None
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
lua.execute(Path('G:/SteamLibrary/steamapps/common/BeamNG.drive/lua/common/mathlib.lua').read_text())
pose=lua.eval("require('hotw/passengerPose')")
character=table(json.loads(read('/hotw/characters.json'))['characters'][0])
spec,locals_,globals_=pose.prepare(character)
def matrix(a):return np.array([a[i]for i in range(1,17)]).reshape(4,4)
def point(a):return matrix(a)[:3,3]
# Blender's original wrist joint offset differs by less than 0.5 mm; leg lengths remain exact.
for side in ('L','R'):
    for chain in ((f'DRIVER:RIG_Arm_{side}',f'DRIVER:RIG_ForeArm_{side}',f'DRIVER:RIG_HAND_{side}'),(f'DRIVER:RIG_Leg_{side}',f'DRIVER:RIG_Shin_{side}',f'DRIVER:RIG_Hill_{side}')):
        for a,b in zip(chain,chain[1:]):
            i,j=spec.names[a],spec.names[b]
            assert abs(np.linalg.norm(point(globals_[j])-point(globals_[i]))-np.linalg.norm(point(spec.rest[j])-point(spec.rest[i])))<(.0005 if 'RIG_Arm_'in a or 'RIG_ForeArm_'in a else 1e-6),(side,a,'stretched')
for i in range(1,len(spec.nodes)+1):
    b=spec.nodes[i];expected=matrix(globals_[i])if b.parent==0 else np.linalg.inv(matrix(globals_[b.parent]))@matrix(globals_[i])
    assert np.max(abs(expected-matrix(locals_[i])))<1e-6
# Passenger legs retain the original driver base, including shoe orientation.
for side in ('L','R'):
    leg=spec.legs[side]
    for i in (leg.hip,leg.knee,leg.ankle,leg.toe):
        np.testing.assert_array_equal(matrix(globals_[i]),matrix(spec.rest[i]))
lua.execute('''
function deepcopy(v)if type(v)~='table'then return v end local out={}for k,x in pairs(v)do out[k]=deepcopy(x)end return out end
local bindings=require('hotw/seatBindings')
seatRotation=quatFromEuler(0,0,0);location=vec3(3,4,1)
local original={[1]=vec3(-.2,0,0),[2]=vec3(.2,0,0),[3]=vec3(0,.4,.1)}
vehicle={getID=function()return 1 end,getJBeamFilename=function()return 'test'end,getPosition=function()return location end,getDirectionVectorUp=function()return seatRotation*vec3(0,0,1)end,
 getNodePosition=function(_,id)return seatRotation*original[id]end}
data={vehicleDirectory='/vehicles/test/',nodes={},occupantSlotsById={}}
for i,p in pairs(original)do data.nodes[i]={pos=p,partPath='seatPart'}end
nativeSeats={}
for i,id in ipairs({'FL','FR','RL','RC','RR'})do
 data.occupantSlotsById[id]={nodeMove={x=id:find('L')and .4 or id:find('R$')and -.4 or 0,y=i<3 and .1 or 1,z=.5},nodeRotate1={x=-15},defaultPermissionMode=i==1 and 'driver'or 'passenger'}
 nativeSeats[i]={seatId=id,seatPartPath='seatPart',partPath='occupant/'..id,isDriver=i==1,occupied=i==1}
end
nativeCreated,nativeCleared=0,0
local function nativeSeat(name)for _,seat in ipairs(nativeSeats)do if seat.seatId==name then return seat end end end
gameplay_seatOccupants={getSeats=function()return nativeSeats end,setDummyOccupant=function(id,name)
 local seat=assert(nativeSeat(name));assert(not seat.occupied,'HOTW replaced an existing native occupant')
 nativeCreated=nativeCreated+1;seat.occupied=true;seat.occupantType='dummy';seat.weight=89;seat.color='owned';return true
end,clearDummyOccupant=function(id,name)
 local seat=assert(nativeSeat(name));assert(seat.occupantType=='dummy','HOTW cleared a player')
 nativeCleared=nativeCleared+1;seat.occupied=false;seat.occupantType=nil;seat.weight=nil;seat.color=nil;return true
end}
local seats,rows=bindings.discover(vehicle,data)
assert(#seats==5 and rows==2)
assert(bindings.driverReference(vehicle,data).kind=='seat nodes')
local target=seats[2]
for i=1,60 do
 seatRotation=quatFromEuler(.1*math.sin(i),.05*math.cos(i),.03*i)
 local position,rotation=bindings.world(vehicle,target)
 assert((position-(location+seatRotation*target.position)):length()<1e-6,'Passenger slid off physical seat')
 assert((rotation*vec3(0,0,1)-seatRotation*(target.rotation*vec3(0,0,1))):length()<1e-6)
end
-- Selection registers an owned native seat without changing existing occupants.
be={getPlayerVehicle=function()return vehicle end,getObjectByID=function()return vehicle end}
core_vehicle_manager={getVehicleData=function()return {vdata=data}end}
local saved
readFile=function()return nil end
jsonReadFile=function(path)if path=='/settings/hotw/passengers.json'then return saved end end
jsonWriteFile=function(path,v)assert(path=='/settings/hotw/passengers.json');if failSave then return false end saved=deepcopy(v);return true end
FS={directoryCreate=function()end,fileExists=function()return false end}
local chars={{id='a',name='A'},{id='b',name='B'}}
package.loaded['hotw/characters']={state=function()return {characters=chars}end,find=function(id)for _,c in ipairs(chars)do if c.id==id then return c end end end}
pedalHeight=.2;footReads=0
package.loaded['hotw/fullBodyRenderer']={getPassengerFeet=function()
 footReads=footReads+1;local p=location+vehicle:getDirectionVectorUp()*pedalHeight
 return {vehicleId=1,L={sole=p,heel=p},R={sole=p,heel=p}}
end,getPresentationFrame=function()
 local seats=bindings.discover(vehicle,data);local driver=seats[1]
 local position,rotation=bindings.world(vehicle,driver)
 return {vehicleId=1,origin=position+rotation*vec3(.1,.2,.3),rotation=rotation}
end}
settings={getValue=function()return true end}
local validate=require('hotw/uiSettings').validate
enabled=true;driverOptions=validate({});package.loaded['hotw/uiSettings']={validate=validate,get=function()driverOptions.general.enabled=enabled;return driverOptions end}
builds,draws,removed=0,0,0
local actors={}
package.loaded['hotw/passengerActors']={create=function(c)builds=builds+1;local a={character=c.id,spec={names={['DRIVER:RIG_Hips']=1}},base={{1,0,0,.02,0,1,0,.4,0,0,1,-.45,0,0,0,1}}};actors[a]=true;return a end,
 draw=function(a,position,rotation)draws=draws+1;a.visible=true;a.position=position;a.rotation=rotation end,hide=function(a)if a then a.visible=false end end,
 remove=function(a)if a then removed=removed+1;actors[a]=nil end end,
 hideAll=function()for a in pairs(actors)do a.visible=false end end,clear=function()actors={}end,diagnostics=function()return {}end}
local p=require('hotw/passengers')
assert(#p.state().seats==5)
assert(p.state().links.animation.headPhysics==true)
assert(p.setOptionLink('animation','headPhysics',false).success)
assert(p.diagnostics().options.animation.headPhysics==false and driverOptions.animation.headPhysics==true)
assert(saved.links.animation.headPhysics==false and saved.options==nil)
assert(p.setOptionLink('animation','headPhysics',true).success)
driverOptions=validate({animation={headPhysics=false}})
assert(p.diagnostics().options.animation.headPhysics==false,'Main toggle did not disable both targets')
driverOptions=validate({});assert(p.diagnostics().options.animation.headPhysics==true)
assert(p.diagnostics().options.animation.eyes,'Eye animation must default on for passengers')
assert(p.setOptionLink('animation','eyes',false).success)
assert(not p.diagnostics().options.animation.eyes and driverOptions.animation.eyes,'Passenger eye opt-out changed driver')
assert(p.setOptionLink('animation','eyes',true).success)
driverOptions=validate({animation={eyes=false}})
assert(not p.diagnostics().options.animation.eyes,'Main eye switch did not disable passengers')
driverOptions=validate({})
assert(not p.setOptionLink('animation','steering',true).success,'Passenger accepted driver-only motion')
assert(not p.setSeat('FL',true).success)
assert(not p.setSeat('../unsafe',true).success)
assert(p.setAllowed('b',false).success)
local added=p.setSeat('FR',true);assert(added.success,added.message)
assert(saved.seats.front=='a')
for i=1,120 do pedalHeight=i*.01;p.step()end
assert(builds==1,'Passenger rebuilt every frame')
assert(nativeCreated==0 and not nativeSeats[2].occupied,'Hidden official occupants were created')
assert(footReads==0,'Passenger sampled the driver pedal animation')
assert(p.setAllowed('a',false).success)
assert(not p.setSeat('RL',true).success,'Empty eligibility pool accepted')
assert(saved.seats.front=='a','Eligibility change rerolled an existing passenger')
nativeSeats[2].occupied=true;nativeSeats[2].occupantType=nil;p.presenceChanged();p.step()
for a in pairs(actors)do assert(not a.visible,'Passenger overlaps native occupant')end
nativeSeats[2].occupantType='player';nativeSeats[2].player=0;p.presenceChanged();p.step()
for a in pairs(actors)do assert(a.visible,'Moving local player to a passenger seat removed HOTW character')end
assert(not p.state().seats[2].blocked,'Local player seat was blocked')
nativeSeats[2].player=1;p.presenceChanged();p.step()
for a in pairs(actors)do assert(not a.visible,'Another local/multiplayer participant lost their native avatar')end
nativeSeats[2].player=nil
nativeSeats[2].occupantType='dummy';p.presenceChanged();p.step()
for a in pairs(actors)do assert(a.visible,'Native dummy prevented HOTW replacement')end
enabled=false;p.step();enabled=true
assert(p.setSeat('FR',false).success)
assert(removed==1)
assert(p.setAllowed('a',true).success)
failSave=true;assert(not p.setSeat('RL',true).success);failSave=false
assert(saved.seats['row:2:1']==nil,'Failed transaction persisted')
p.clear();assert(#p.state().seats==5,'Saved preferences did not reload')
assert(p.state().frontHeight==0 and p.state().rearHeight==0,'Old settings height migration failed')
assert(p.setSeat('RL',true).success and p.setSeat('FR',true).success)
p.step()
local before={};for _,a in ipairs(p.diagnostics().seats)do before[a.seat]=vec3(a.position)end
local built=builds
assert(p.setRearHeight(-.12).success);p.step()
for _,a in ipairs(p.diagnostics().seats)do
 local delta=vec3(a.position)-before[a.seat]
 assert((delta-(a.seat=='RL'and vehicle:getDirectionVectorUp()*-.12 or vec3(0,0,0))):length()<1e-10,'Height changed front passenger or wrong axis')
end
assert(builds==built,'Height rebuilt passengers')
assert(saved.rearHeight==-.12 and saved.vehicles==nil,'Height must be global')
assert(not p.setRearHeight(.31).success and not p.setRearHeight(0/0).success and not p.setRearHeight('bad').success)
local rearPosition={};for _,a in ipairs(p.diagnostics().seats)do rearPosition[a.seat]=vec3(a.position)end
local driverOrigin=package.loaded['hotw/fullBodyRenderer'].getPresentationFrame().origin
assert(p.setFrontHeight(.08).success);p.step()
for _,a in ipairs(p.diagnostics().seats)do
 local delta=vec3(a.position)-rearPosition[a.seat]
 assert((delta-(a.seat=='FR'and vehicle:getDirectionVectorUp()*.08 or vec3(0,0,0))):length()<1e-10,'Front height changed a rear passenger or used the wrong axis')
end
assert((package.loaded['hotw/fullBodyRenderer'].getPresentationFrame().origin-driverOrigin):length()<1e-10,'Passenger height changed the driver')
assert(builds==built,'Front height rebuilt passengers')
assert(saved.frontHeight==.08 and saved.rearHeight==-.12 and saved.vehicles==nil,'Front/rear heights must save independently and globally')
assert(not p.setFrontHeight(-.31).success and not p.setFrontHeight(0/0).success and not p.setFrontHeight(math.huge).success and not p.setFrontHeight('bad').success)
failSave=true;assert(not p.setFrontHeight(.11).success);failSave=false
assert(p.state().frontHeight==.08 and saved.frontHeight==.08,'Failed front-height save changed the working setting')
p.clear();assert(p.state().frontHeight==.08 and p.state().rearHeight==-.12,'Global heights were not retained')
local second=setmetatable({getID=function()return 2 end,getJBeamFilename=function()return 'second'end},{__index=vehicle})
local secondData=deepcopy(data);secondData.vehicleDirectory='/vehicles/second/'
local cars={[1]=vehicle,[2]=second};local focus=vehicle
be.getPlayerVehicle=function()return focus end;be.getObjectByID=function(_,id)return cars[id]end
core_vehicle_manager.getVehicleData=function(id)return {vdata=id==2 and secondData or data}end
package.loaded['hotw/fullBodyRenderer'].getPresentationFrame=function()
 if not focus.getNodePosition then return end
 local d=focus:getID()==2 and secondData or data
 local seats=bindings.discover(focus,d);local driver=seats[1]
 local position,rotation=bindings.world(focus,driver)
 return {vehicleId=focus:getID(),origin=position+rotation*vec3(.1,.2,.3),rotation=rotation}
end
p.step();focus=second;p.step()
assert(p.state().frontHeight==.08 and p.state().rearHeight==-.12,'Height adjustments did not follow passengers to a new vehicle')
local state=p.state();local selected=0
for _,s in ipairs(state.seats)do if not s.driver and s.enabled then selected=selected+1 end end
assert(selected==2,'Global passenger seats were not inherited by a new model')
for a in pairs(actors)do if a.visible then assert(a.position,'Visible passenger missing position')end end
local diag=p.diagnostics();local currentVisible,oldVisible=0,0
for _,a in ipairs(diag.seats)do if a.visible then if a.vehicle==2 then currentVisible=currentVisible+1 else oldVisible=oldVisible+1 end end end
assert(currentVisible==2 and oldVisible==0,'Passengers did not leave the previous car')
focus=vehicle;p.step();diag=p.diagnostics()
for _,a in ipairs(diag.seats)do assert(not a.visible or a.vehicle==1,'Return switch left passengers in another vehicle')end
-- Walking transfers focus to the unicycle, not passenger ownership.
local seated=focus
gameplay_walk={isWalking=function()return true end}
focus={getID=function()return 99 end}
for i=1,50 do p.step(.016,.016)end
diag=p.diagnostics();local visible=0
for _,a in ipairs(diag.seats)do if a.visible then assert(a.vehicle==1,'Walking moved passengers out of the last car');visible=visible+1 end end
assert(visible==2,'Passengers disappeared while walking')
focus=second;gameplay_walk.isWalking=function()return false end;p.step()
diag=p.diagnostics();visible=0
for _,a in ipairs(diag.seats)do if a.visible then assert(a.vehicle==2,'Entering another car left old passengers visible');visible=visible+1 end end
assert(visible==2,'New car lost global passengers after walking')
focus=seated;p.step()
-- One-time migration adopts the current car's old choices, then drops per-car preferences.
p.clear();saved={schema=1,vehicles={['/vehicles/test/']={FR='a'}},allowed={b=false},rearHeight=-.12}
assert(p.state().seats[2].enabled and saved.seats.front=='a'and saved.vehicles==nil,'Old current-car selection was not migrated')
-- An earlier release can leave a saved passenger whose assets are now optional.
p.clear();saved={schema=1,seats={front='missing',['row:2:1']='b'},allowed={a=false,b=false}}
assert(not p.state().seats[2].enabled and saved.seats.front=='missing')
assert(not p.setSeat('FR',true).success and saved.seats.front=='missing','Missing passenger replaced without an eligible character')
assert(p.setAllowed('a',true).success)
local replaced=p.setSeat('FR',true)
assert(replaced.success and replaced.seats[2].enabled and saved.seats.front=='a','Unavailable front passenger was not replaced')
assert(saved.seats['row:2:1']=='b','Replacing the front passenger changed a different seat')
p.clear();assert(p.state().seats[2].enabled,'Replacement was not retained after reload')
p.step()
local frontVisible=false
for _,actor in ipairs(p.diagnostics().seats)do if actor.seat=='FR' and actor.character=='a' and actor.visible then frontVisible=true end end
assert(frontVisible,'Replacement front passenger was not rendered')
-- Legacy passenger pelvis placement follows physical cushions even when the
-- driver's neutral wheel frame is central or laterally misconfigured.
p.clear();saved={schema=1,seats={front='a'},allowed={b=false}}
local discover=bindings.discover
bindings.discover=function(v,d)
 local seats,rows=discover(v,d)
 for _,s in ipairs(seats)do s.legacy=true;s.partPath=nil end
 return seats,rows
end
package.loaded['hotw/fullBodyRenderer'].getPresentationFrame=function()
 return {vehicleId=1,origin=location+seatRotation*vec3(0,-.3,1),rotation=seatRotation,
  calibrationOffset=seatRotation*vec3(.1,.02,-.03)}
end
focus=vehicle
for i=1,40 do
 seatRotation=quatFromEuler(.1*math.sin(i),.08*math.cos(i),i*.13)
 p.step(.016,.016)
 for a in pairs(actors)do if a.visible then
  local pelvis=a.position+a.rotation*vec3(.02,.4,-.45)
  local localPelvis=seatRotation:inversed()*(pelvis-location)
  local seats=bindings.discover(vehicle,data);local seat=seats[2]
  assert(math.abs(localPelvis.x-seat.position.x-.1)<1e-8,'Legacy passenger ignored cushion center or explicit Body lateral offset')
 end end
end

''')
print('PASS: rigid limbs, original driver leg pose, seat transforms, layout, stable selection, dummy replacement/player protection, separate head settings, persistence and lifecycle.')
