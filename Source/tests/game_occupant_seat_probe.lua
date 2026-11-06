-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={dependencies={'hotw'}}
local stage,time,at=0,0,0;local result={success=false,snapshots={}}
local p=require('hotw/passengers')
local validating=false;local distanceStart;local minimumSteer,maximumSteer=0,0
local function advance(n)stage=n;at=time end
local function finish(err)result.success=not err;result.error=err and tostring(err);result.finished=true;jsonWriteFile('/settings/hotw_tab_navigation_result.json',result,true)end
local function interface(show)
 local ui=require('hotw/uiSettings').state();ui.general.enabled=true;ui.general.motionBlurMask=false;ui.visibility.head=true;ui.visibility.officialDriver=show;ui.animation.headPhysics=true
 assert(require('hotw/uiSettings').apply(ui).success);assert(p.setOptionLink('visibility','officialDriver',true).success);assert(p.setOptionLink('animation','headPhysics',true).success)
end
local function snapshot(name)
 local v=be:getPlayerVehicle(0);local data=core_vehicle_manager.getVehicleData(v:getID()).vdata
 local row={name=name,model=v:getJBeamFilename(),native=gameplay_seatOccupants.getSeats(v:getID()),presence=gameplay_seatOccupants.getPlayerPresence(0),state=p.state(),passengers=p.diagnostics(),meshes={},seatMeshes={},camera=data.cameraRefNodes,body=require('hotw/fullBodyRenderer').getPresentationFrame()}
 local driver=row.body;row.body=driver and{origin=driver.origin:toTable(),rotation={driver.rotation.x,driver.rotation.y,driver.rotation.z,driver.rotation.w}}
 for _,list in ipairs({data.flexbodies or {},data.props or {}})do for _,m in pairs(list)do
  local kind=m.originalMesh or m.mesh
  if kind=='character_head'or kind=='character_torso'then row.meshes[#row.meshes+1]={mesh=m.mesh,kind=kind,path=m.partPath,alpha=v:getMeshAlpha(m.mesh)}end
  if kind and kind:lower():find('seat',1,true)then
   local entry={mesh=kind,path=m.partPath,key=m.hotwSeatKey,nodes={},groups=m.group,bindings=m._group_nodes,fid=m.fid}
   for _,id in ipairs(m.hotwSeatNodes or {})do local n=data.nodes[id];entry.nodes[#entry.nodes+1]={id=id,pos=n.pos:toTable(),name=n.name}end
   row.seatMeshes[#row.seatMeshes+1]=entry
  end
 end end
 local wheel=require('hotw/wheelSelector').select(data.props,true)
 if wheel then
  local obj=v:getProp(wheel.pid)
  row.wheel={mesh=wheel.originalMesh or wheel.mesh,reference=data.nodes[wheel.idRef].pos:toTable(),live=obj:getLiveTransformWorld():getColumn(3):toTable(),base=obj:getBaseTranslationGlobal():toTable()}
 end
 row.bindings={};for _,s in ipairs(require('hotw/seatBindings').discover(v,data))do row.bindings[#row.bindings+1]={id=s.id,driver=s.driver,position=s.position:toTable(),reference=s.reference,partPath=s.partPath,seatPartPath=s.seatPartPath}end
 row.driverInterior=require('hotw/fullBodyRenderer').diagnostics().interior
 row.cameraName=core_camera.getActiveCamName(0);row.pelvis={};local actorSeats={}
 for actor in pairs(require('hotw/passengerActors').maskActors())do if actor.visible then
  local hip=actor.base[actor.spec.names['DRIVER:RIG_Hips']]
  local world=actor.position+actor.rotation*vec3(hip[4],hip[8],hip[12])
  local inverse=quatFromDir(v:getDirectionVector(),v:getDirectionVectorUp()):inversed()
  local seatId;for _,d in ipairs(row.passengers.seats)do if d.visible and d.position and(vec3(d.position)-actor.position):length()<.001 then seatId=d.seat;break end end;actorSeats[actor]=seatId
  local entry={seat=seatId,localPosition=(inverse*(world-v:getPosition())):toTable(),visibility=actor.visibilityKey}
  row.pelvis[#row.pelvis+1]=entry
  local transform=actor.object:getTransform()
  assert((transform:getColumn(3)-actor.position):length()<.001,'Native passenger lost its seat transform')
 end end
 if validating then
  if name:find('registered',1,true)then
   local count=0;local shown=name=='registered_shown'
   for _,seat in ipairs(row.native)do if not seat.isDriver then
    count=count+1;assert(seat.occupied and seat.occupantType=='dummy','HOTW passenger still listed as empty: '..seat.seatId)
    for _,mesh in ipairs(row.meshes)do if mesh.path==seat.partPath then assert((mesh.alpha>0)==shown,'Official mesh did not follow passenger toggle: '..name..' '..seat.seatId)end end
   end end
   assert(count==3 and row.passengers.visible==3,'Expected all three registered HOTW passengers')
   for _,a in ipairs(row.passengers.seats)do if a.visible then assert(a.physics.source=='inertia','Native Bob physics replaced HOTW head inertia')end end
  end
  if name:find('dummy_',1,true)or name:find('player_passenger_',1,true)then
   assert(row.passengers.visible==1,'HOTW passenger disappeared after native occupancy change: '..name)
   local shown=name:find('_shown',1,true)~=nil
   local found=false
   for _,seat in ipairs(row.native)do if seat.seatId=='FR'then
    found=true;assert(seat.occupied,'Native occupant was removed')
    if name:find('dummy_',1,true)then assert(seat.occupantType=='dummy'and seat.weight==73,'Native dummy changed')
    else assert(seat.player==0 and row.presence.seatId=='FR','Local player was moved out of passenger seat')end
    for _,mesh in ipairs(row.meshes)do if mesh.path==seat.partPath then assert((mesh.alpha>0)==shown,'Official passenger visibility ignored toggle: '..name..' '..mesh.kind)end end
   end end
   assert(found,'Native FR seat missing')
  end
  if name=='player_interior'then
   assert(row.cameraName=='occupant.FR'and not row.driverInterior,'Passenger camera hid the driver head')
   for _,entry in ipairs(row.pelvis)do assert(entry.visibility:sub(1,5)=='false','Own passenger head visible in interior camera')end
  end
  if name=='disabled'then
   assert(row.passengers.visible==0,'HOTW passengers not hidden on disable')
   for _,seat in ipairs(row.native)do if seat.seatId=='FR'then for _,mesh in ipairs(row.meshes)do if mesh.path==seat.partPath then assert(mesh.alpha>0,'Native occupant not restored on disable')end end end end
  end
  if name=='stagea'or name=='stagea_driving'or name=='silvia'then
   local driver;for _,seat in ipairs(row.bindings)do if seat.driver then driver=seat end end
   assert(driver and driver.position[1]<0,'RHD driver side is incorrect: '..name)
   assert(row.passengers.visible==#row.bindings-1,'Missing physical-seat passenger: '..name)
   for actor in pairs(require('hotw/passengerActors').maskActors())do if actor.visible then
    local physical;for _,seat in ipairs(require('hotw/seatBindings').discover(v,data))do if seat.id==actorSeats[actor] then physical=seat;break end end
    assert(physical,'Physical seat disappeared')
    local position,rotation=require('hotw/seatBindings').world(v,physical)
    local hip=actor.base[actor.spec.names['DRIVER:RIG_Hips']]
    local pelvis=actor.position+actor.rotation*vec3(hip[4],hip[8],hip[12])
    local calibration=driver and require('hotw/fullBodyRenderer').getPresentationFrame().calibrationOffset or vec3()
    assert(math.abs((pelvis-position-calibration):dot(rotation*vec3(1,0,0)))<.005,'Passenger pelvis is outside actual seat: '..name)
   end end
  end
 end
 result.snapshots[#result.snapshots+1]=row;jsonWriteFile('/settings/hotw_occupant_probe_partial.json',result,true)
end
function M.onUpdate(dt)
 if result.finished then return end;time=time+(dt or 0)
 local ok,err=pcall(function()
  if stage==0 and time>4 then freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json',nil,nil,false);advance(1)
  elseif stage==1 and time-at>9 then core_vehicles.replaceVehicle('etk800',{});advance(2)
  elseif stage==2 and time-at>8 then
   interface(false);for _,c in ipairs(require('hotw/characters').state().characters)do assert(p.setAllowed(c.id,c.id=='default').success)end
   for _,s in ipairs(p.state().seats)do if not s.driver then assert(p.setSeat(s.id,s.id=='FR').success)end end
   commands.setGameCamera();core_camera.setByName(0,'orbit',false);advance(3)
  elseif stage==3 and time-at>2 then
   assert(p.setSeat('RL',true).success);assert(p.setSeat('RR',true).success);advance(30)
  elseif stage==30 and time-at>2 then snapshot('registered');interface(true);advance(31)
  elseif stage==31 and time-at>2 then snapshot('registered_shown');assert(p.setOptionLink('visibility','officialDriver',false).success);advance(32)
  elseif stage==32 and time-at>2 then snapshot('registered_unlinked');interface(false);assert(p.setSeat('RL',false).success);assert(p.setSeat('RR',false).success);advance(33)
  elseif stage==33 and time-at>2 then
   local entries=gameplay_seatOccupants.getSeats(be:getPlayerVehicle(0):getID())
   for _,seat in ipairs(entries)do if not seat.isDriver then assert(seat.occupied==(seat.seatId=='FR'),'Owned registration leaked after passenger removal')end end
   snapshot('before');assert(gameplay_seatOccupants.setDummyOccupant(be:getPlayerVehicle(0):getID(),'FR',73));advance(4)
  elseif stage==4 and time-at>2 then snapshot('dummy_hidden');interface(true);advance(5)
  elseif stage==5 and time-at>1 then snapshot('dummy_shown');interface(false);advance(6)
  elseif stage==6 and time-at>1 then snapshot('dummy_hidden_again');gameplay_seatOccupants.clearDummyOccupant(be:getPlayerVehicle(0):getID(),'FR');assert(gameplay_seatOccupants.requestEnterSeat(be:getPlayerVehicle(0):getID(),'FR',0));advance(8)
  elseif stage==7 and time-at>1 then assert(gameplay_seatOccupants.requestEnterSeat(be:getPlayerVehicle(0):getID(),'FR',0));advance(8)
  elseif stage==8 and time-at>3 then snapshot('player_passenger_hidden');interface(true);advance(9)
  elseif stage==9 and time-at>1 then snapshot('player_passenger_shown');interface(false);advance(10)
  elseif stage==10 and time-at>1 then snapshot('player_passenger_hidden_again');commands.setGameCamera();core_camera.setByName(0,'occupant.FR',false);advance(20)
  elseif stage==20 and time-at>2 then snapshot('player_interior');commands.setGameCamera();core_camera.setByName(0,'orbit',false);local ui=require('hotw/uiSettings').state();ui.general.enabled=false;assert(require('hotw/uiSettings').apply(ui).success);advance(21)
  elseif stage==21 and time-at>1 then snapshot('disabled');interface(false);advance(22)
  elseif stage==22 and time-at>2 then snapshot('player_passenger_reenabled');core_vehicles.replaceVehicle('stagayar',{});advance(11)
  elseif stage==11 and time-at>10 then
   interface(false);for _,s in ipairs(p.state().seats)do if not s.driver and s.available then assert(p.setSeat(s.id,true).success)end end
   commands.setGameCamera();core_camera.setByName(0,'orbit',false);advance(12)
  elseif stage==12 and time-at>3 then snapshot('stagea');screenshot.doScreenshot(nil,nil,'/settings/hotw_ui_grip_stagea_probe','png');advance(13)
  elseif stage==13 and time-at>1 then
   distanceStart=be:getPlayerVehicle(0):getPosition();be:getPlayerVehicle(0):queueLuaCommand([[electrics.setIgnitionLevel(2);input.event('parkingbrake',0,1);controller.mainController.setState({grb_bhv='arcade',grb_mde='D'});input.event('throttle',.5,1)]]);advance(14)
  elseif stage==14 then
   local steer=.5*math.sin((time-at)*math.pi/2);minimumSteer=math.min(minimumSteer,steer);maximumSteer=math.max(maximumSteer,steer)
   be:getPlayerVehicle(0):queueLuaCommand(string.format("input.event('steering',%.6f,1)",steer))
   if time-at>8 then
    result.distance=(be:getPlayerVehicle(0):getPosition()-distanceStart):length();assert(result.distance>2,'Stagea did not drive');assert(minimumSteer<-.4 and maximumSteer>.4,'Both steering directions not exercised');snapshot('stagea_driving')
    be:getPlayerVehicle(0):queueLuaCommand([[input.event('throttle',0,1);input.event('brake',1,1)]]);core_vehicles.replaceVehicle('slivki',{config='/vehicles/slivki/Silvia Wang 808 (M).pc'});advance(15)
   end
  elseif stage==15 and time-at>10 then
   interface(false);for _,seat in ipairs(p.state().seats)do if not seat.driver and seat.available then assert(p.setSeat(seat.id,true).success)end end
   commands.setGameCamera();core_camera.setByName(0,'orbit',false);advance(16)
  elseif stage==16 and time-at>3 then snapshot('silvia');screenshot.doScreenshot(nil,nil,'/settings/hotw_ui_grip_silvia_seats','png');advance(17)
  elseif stage==17 and time-at>1 then finish()
  end
  assert(time<150,'Occupant/seat probe timed out')
 end)
 if not ok then finish(err)end
end
return M
