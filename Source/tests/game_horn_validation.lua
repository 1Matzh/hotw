-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={dependencies={'hotw'}}
local result={success=false,cases={}};local stage,time,at=0,0,0
local previousWrist,vehicleId,automatic,paddleLive
local function advance(n)stage=n;at=time end
local function finish(err)
 result.success=not err;result.error=err and tostring(err);result.finished=true
 jsonWriteFile('/settings/hotw_horn_validation.json',result,true);stage=99
end
local function checkArms()
 local skeleton=require('hotw/fullBodyRenderer').getDebugSkeleton()
 if not skeleton then return end
 local bones={};for _,b in ipairs(skeleton.bones)do bones[b.name]=vec3(b.position)end
 result.armAlignment=result.armAlignment or {samples=0,maxGap=0}
 for _,side in ipairs({'L','R'})do
  local elbow=bones['DRIVER:RIG_ForeArm_'..side];local wrist=bones['DRIVER:RIG_HAND_'..side]
  local helper=bones['DRIVER:RIG_ForeArm_END_'..side]
  local axis=wrist-elbow;local offset=helper-elbow
  local t=offset:dot(axis)/axis:dot(axis)
  local gap=(offset-axis*t):length()
  assert(gap<.0001 and t>0 and t<1,'Intermediate forearm separated from elbow/wrist')
  result.armAlignment.samples=result.armAlignment.samples+1;result.armAlignment.maxGap=math.max(result.armAlignment.maxGap,gap)
 end
end
local function stock(hidden)
 local v=assert(be:getPlayerVehicle(0));local data=assert(core_vehicle_manager.getVehicleData(v:getID())).vdata
 local count=0
 for _,entries in ipairs({data.props or{},data.flexbodies or{}})do for _,entry in pairs(entries)do
  if type(entry.partPath)=='string'and entry.partPath:match('/occupant_generic$')then
   local mesh=entry.originalMesh or entry.mesh
   if mesh=='character_head'or mesh=='character_torso'or mesh=='hotw_native_occupant_empty'then
    count=count+1;assert((mesh=='hotw_native_occupant_empty')==hidden,'Official occupant mesh not restored/substituted: '..mesh)
   end
  end
 end end
 assert(count>0,'Fixture has no official occupant geometry')
 return count
end
local function startPaddleTest(vehicle,side)
 local data=core_vehicle_manager.getVehicleData(vehicle:getID()).vdata
 local live={side=side,props={},peak={L=0,R=0},wristError=0}
 for _,p in pairs(data.props)do
  if p.hotwPaddleSide then
   local prop=vehicle:getProp(p.pid)
   live.props[p.hotwPaddleSide]={prop=prop,base=vec3(prop:getBaseTranslationGlobal())}
  end
 end
 assert(live.props.L and live.props.R,'Native paddle props missing')
 local _,wrist=require('hotw/fullBodyRenderer').getNativeHand(side)
 live.wrist={wrist[4],wrist[8],wrist[12]}
 local shifts=require('hotw/shiftAnimation');shifts.event(vehicle:getID(),'paddle',side=='R'and 1 or -1)
 local channel=shifts.step(0,false)[side];assert(channel.duration>=.4,'Native paddle is still too short')
 live.duration=channel.duration;paddleLive=live
end
function M.onUpdate(dt)
 if stage==99 then return end;time=time+(dt or 0)
 local ok,err=pcall(function()
  local v=be:getPlayerVehicle(0)
  if stage==0 and time>4 then freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json',nil,nil,false);advance(1)
  elseif stage==1 and time-at>15 then core_vehicles.replaceVehicle('etk800',{});advance(2)
  elseif stage==2 and time-at>10 and v then
   if (jsonReadFile('/settings/hotw_hub_test_request.json')or{}).enabled then
    jsonWriteFile('/settings/hotw_hub_session.json',require('hotw/hubBridge').start(),true)
    result.hubBrowserAPI={localAddress=true}
   end
   local ui=require('hotw/uiSettings').state();ui.general.enabled=true;ui.visibility.head=true;ui.animation.horn=true;ui.animation.shifting=true
   assert(require('hotw/uiSettings').validate({}).animation.headView,'First-person view default is disabled')
   assert(require('hotw/uiSettings').apply(ui).success)
   assert(require('hotw/characters').select('default').success)
   commands.setGameCamera();core_camera.setByName(0,'orbit',false)
   v:queueLuaCommand([[electrics.setIgnitionLevel(2);input.event('parkingbrake',1,1);electrics.horn(false)]])
   advance(3)
  elseif stage==3 and time-at>3 then
   assert(require('hotw/fullBodyRenderer').isDrawing(),'Driver did not render')
   local wheel=require('hotw/wheelSettings');local settings=wheel.state();local grip=deepcopy(settings.values)
   grip.L.closure=1;grip.R.closure=1;assert(wheel.apply(settings.key,grip,false).success)
   result.handClosure={left=1,right=1}
   settings=wheel.state();local bodyOwner=settings.key..'|'..settings.vehicleKey..'|'..settings.vehicleId
   assert(wheel.applyPosture(bodyOwner,'legExtension',.65).success)
   assert(wheel.state().values.arms.legExtension==.65,'Native body leg extension missing')
   assert(math.abs(jsonReadFile('/settings/hotw/body.json').vehicles[settings.vehicleKey].legExtension-.65)<.000001,'Leg extension did not save in vehicle body')
   assert(wheel.applyPosture(bodyOwner,'legExtension',0).success)
   assert(wheel.applyPosture(bodyOwner,'elbowWidth',.12).success)
   result.vehicleLegExtension=true
   local data=core_vehicle_manager.getVehicleData(v:getID()).vdata
   local count=0;for _,p in pairs(data.props)do if p.hotwHornSignal==1 then count=count+1;assert(p.pid~=nil and v:getProp(p.pid),'Horn native signal absent')end end
   assert(count==1,'Horn signal duplicated/missing')
   local _,hand=require('hotw/fullBodyRenderer').getNativeHand('R');previousWrist={hand[4],hand[8],hand[12]}
   result.wheel=require('hotw/wheelSettings').state();result.hiddenMeshes=stock(true)
   v:queueLuaCommand('electrics.horn(true)');advance(4)
  elseif stage==4 and time-at>1 then
   local horn=require('hotw/hornAnimation').diagnostics();assert(horn.pressed and horn.active and horn.stage=='hold','Horn not held: '..jsonEncode(horn))
   local native,hand=require('hotw/fullBodyRenderer').getNativeHand('R');assert(type(native)=='string'and native~='','Native horn wrist missing')
   local distance=vec3(hand[4]-previousWrist[1],hand[8]-previousWrist[2],hand[12]-previousWrist[3]):length()
   assert(distance>.035 and distance<.5,'Horn hand failed to move naturally: '..distance)
   result.horn={state=horn,wrist=hand,native=native,distance=distance}
   screenshot.doScreenshot(nil,nil,'/settings/hotw_horn_press','png')
   v:queueLuaCommand('electrics.horn(false)');advance(40)
  elseif stage==40 then
   local horn=require('hotw/hornAnimation').diagnostics()
   local clip=jsonReadFile('/hotw/rigged/horn.json')
   if horn.stage=='return'and horn.phase>clip.holdPhase+.12 then
    result.repress={departure=deepcopy(horn)}
    v:queueLuaCommand('electrics.horn(true)');advance(41)
   elseif time-at>1 then error('Horn did not enter the return path for re-press')end
  elseif stage==41 then
   local horn=require('hotw/hornAnimation').diagnostics()
   if horn.pressed then
    assert(horn.stage=='repress'or horn.stage=='hold','Second honk waited for the wheel endpoint: '..jsonEncode(horn))
    result.repress.resumed=result.repress.resumed or deepcopy(horn)
    if horn.stage=='hold'and time-at>.15 then
     result.repress.contact=deepcopy(horn);v:queueLuaCommand('electrics.horn(false)');advance(5)
    end
   elseif time-at>1 then error('Native re-press signal did not arrive')end
  elseif stage==5 and time-at>1 then
   assert(not require('hotw/hornAnimation').diagnostics().active,'Horn did not release')
   local _,hand=require('hotw/fullBodyRenderer').getNativeHand('R')
   local distance=vec3(hand[4]-previousWrist[1],hand[8]-previousWrist[2],hand[12]-previousWrist[3]):length()
   assert(distance<.025,'Hand did not return to wheel')
   result.returnError=distance;result.paddles={};startPaddleTest(v,'R');advance(50)
  elseif stage==50 or stage==51 then
   for side,entry in pairs(paddleLive.props)do paddleLive.peak[side]=math.max(paddleLive.peak[side],(entry.prop:getBaseTranslationGlobal()-entry.base):length())end
   local _,hand=require('hotw/fullBodyRenderer').getNativeHand(paddleLive.side)
   paddleLive.wristError=math.max(paddleLive.wristError,vec3(hand[4]-paddleLive.wrist[1],hand[8]-paddleLive.wrist[2],hand[12]-paddleLive.wrist[3]):length())
   if time-at>.65 then
    local side=paddleLive.side;local other=side=='R'and 'L'or 'R'
    assert(paddleLive.peak[side]>.004 and paddleLive.peak[other]<.00001,'Wrong paddle movement')
    assert(paddleLive.wristError<.001,'Paddle wrist left the wheel')
    for _,entry in pairs(paddleLive.props)do assert((entry.prop:getBaseTranslationGlobal()-entry.base):length()<.00001,'Paddle failed to return')end
    result.paddles[#result.paddles+1]={side=side,duration=paddleLive.duration,travel=paddleLive.peak[side],wristError=paddleLive.wristError}
    if stage==50 then startPaddleTest(v,'L');advance(51)else advance(52)end
   end
  elseif stage==52 then
   local horn=require('hotw/hornSettings');local editor=horn.open();assert(editor.success and editor.session,'Horn editor unavailable')
   result.hornEditor=editor.session;assert(horn.reset(editor.session).success);advance(53)
  elseif stage==53 and time-at>.3 then
   local _,hand=require('hotw/fullBodyRenderer').getNativeHand('R');result.hornPreviewBase={hand[4],hand[8],hand[12]}
   assert(require('hotw/hornSettings').preview(result.hornEditor,{horn={position={.02,0,-.03},rotation={0,0,0},gripRotation={0,0,0}}}).success)
   advance(54)
  elseif stage==54 and time-at>.3 then
   assert(require('hotw/hornAnimation').diagnostics().active,'Horn calibration has no held preview')
   local _,hand=require('hotw/fullBodyRenderer').getNativeHand('R');local base=result.hornPreviewBase
   local distance=vec3(hand[4]-base[1],hand[8]-base[2],hand[12]-base[3]):length()
   assert(math.abs(distance-math.sqrt(.02*.02+.03*.03))<.002,'Horn contact adjustment not applied: '..distance)
   assert(require('hotw/hornSettings').close(result.hornEditor,true).success)
   local key=require('hotw/wheelSettings').currentKey()
   result.hornSaved=jsonReadFile('/settings/hotw/hands.json').horns[key]
   assert(math.abs(result.hornSaved.position[3]+.03)<.000001,'Horn contact did not persist')
   result.hornAdjustment=distance
   simTimeAuthority.pause(true)
   local ui=require('hotw/uiSettings').state();ui.animation.relaxed=true;assert(require('hotw/uiSettings').apply(ui).success)
   advance(55)
  elseif stage==55 and time-at>.9 then
   local shift=require('hotw/shiftAnimation').diagnostics()
   assert(shift.stage=='relaxed'and shift.weight>.99,'Relaxed hand did not settle: '..jsonEncode(shift))
   assert(jsonReadFile('/settings/hotw/interface.json').settings.animation.relaxed,'Relaxed preference was not saved')
   result.relaxed=deepcopy(shift);result.relaxedPaused=true
   simTimeAuthority.pause(false)
   v:queueLuaCommand('electrics.horn(true)');advance(56)
  elseif stage==56 and time-at>.7 then
   assert(require('hotw/hornAnimation').diagnostics().stage=='hold','Relaxed pose blocked horn')
   v:queueLuaCommand('electrics.horn(false)');advance(57)
  elseif stage==57 and time-at>1 then
   assert(require('hotw/shiftAnimation').diagnostics().stage=='relaxed','Hand did not return to relaxed pose after horn')
   simTimeAuthority.pause(true)
   local ui=require('hotw/uiSettings').state();ui.animation.relaxed=false;assert(require('hotw/uiSettings').apply(ui).success)
   advance(58)
  elseif stage==58 and time-at>.6 then
   assert(not require('hotw/shiftAnimation').diagnostics().right,'Relaxed hand did not return to wheel')
   result.relaxedOffPaused=true;simTimeAuthority.pause(false)
   vehicleId=v:getID();result.presenceBefore=gameplay_seatOccupants.getPlayerPresence(0)
   assert(extensions.hotw.setEnabled(false).success);advance(6)
  elseif stage==6 and time-at>7 then
   result.restoredMeshes=stock(false);result.presenceDisabled=gameplay_seatOccupants.getPlayerPresence(0)
   assert(result.presenceBefore.vehicleId==result.presenceDisabled.vehicleId and (result.presenceBefore.seatId or 'FL')==(result.presenceDisabled.seatId or 'FL') and result.presenceBefore.permissionMode==result.presenceDisabled.permissionMode,'Toggle moved player out of seat')
   assert(not require('hotw/fullBodyRenderer').isDrawing(),'HOTW visible while disabled')
   assert(extensions.hotw.setEnabled(true).success);advance(7)
  elseif stage==7 and time-at>7 then
   assert(require('hotw/fullBodyRenderer').isDrawing(),'Driver did not return after enabling')
   result.enabledMeshes=stock(true);result.enabledHorn=require('hotw/hornAnimation').diagnostics()
   jsonWriteFile('/settings/hotw_hand_anchor_request.json',{expires=os.time()+300,reuseVehicle=true,timeout=125},true)
   automatic=require('hotw/autoHandsTest');automatic.onExtensionLoaded();advance(8)
  elseif stage==8 then
   automatic.onUpdate(dt)
   local check=automatic.diagnostics()
   if check.finished then result.automatic=check;assert(check.success,check.error or check.restoreError);finish()end
  end
  if stage>=3 and stage<=52 then checkArms()end
 end)
 if not ok then finish(err)end
 if time>230 and stage~=99 then finish('Native horn/lifecycle validation timed out at '..stage)end
end
return M
