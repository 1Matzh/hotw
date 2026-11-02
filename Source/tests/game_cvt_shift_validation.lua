-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Temporary native regression: real Aurata CVT selector, not injected events.
local M={};M.dependencies={'hotw'}
local request,stage,elapsed,at=nil,0,0,0
local cases={{'D',2},{'N',0},{'R',-1},{'P',1},{'N',0}}
local vehicles={{model='utv',config='base',key='utv_gear_shifter'}}
local vehicleIndex,bridgeStarts,actorEvents,renewAt=1,0,0,0
local originalShiftEvent
local index,events,active,queried,sampleAt=1,0,false,false,0
local minRatio,maxRatio=math.huge,-math.huge
local result={finished=false,success=false,checks={}}
local function nextStage(value)stage=value;at=elapsed end
function M.gearState(value)
 result.latest=value
 if stage==7 and type(value.ratio)=='number'then minRatio=math.min(minRatio,value.ratio);maxRatio=math.max(maxRatio,value.ratio)end
end
local function sample(vehicle)
 vehicle:queueLuaCommand("local g=powertrain.getDevicesByCategory('gearbox')[1];if not g then for _,d in pairs(powertrain.getDevicesByCategory('gearbox'))do g=d;break end end;obj:queueGameEngineLua('extensions.hotwHandAnchorTest.gearState('..serialize({kind=g and g.type,ratio=g and g.gearRatio,gear=electrics.values.gear,index=electrics.values.gearIndex,speed=electrics.values.wheelspeed})..')')")
end
local function nativeHand(side)
 local raw,expected=require('hotw/fullBodyRenderer').getNativeHand(side)
 assert(raw and expected,'Native hand unavailable')
 local p={};for value in raw:gmatch('%S+')do p[#p+1]=tonumber(value)end
 assert(#p==7 and(vec3(p[1],p[2],p[3])-vec3(expected[4],expected[8],expected[12])):length()<.002,'Native hand differs from IK')
end
function M.onExtensionLoaded()
 request=jsonReadFile('/settings/hotw_hand_anchor_request.json');FS:removeFile('/settings/hotw_hand_anchor_request.json')
 if not request or request.expires<os.time()then request=nil end
 vehicles=jsonReadFile('/hotw/testing/cvt-vehicles.json')or vehicles
 originalShiftEvent=extensions.hotw.onShiftEvent
 extensions.hotw.onShiftEvent=function(id,kind,direction,token,phase)
  if phase=='begin'then bridgeStarts=bridgeStarts+1 end
  return originalShiftEvent(id,kind,direction,token,phase)
 end
end
function M.onExtensionUnloaded()if originalShiftEvent and extensions.hotw then extensions.hotw.onShiftEvent=originalShiftEvent end end
function M.onUpdate(dt)
 if not request or result.finished then return end
 elapsed=elapsed+(dt or 0)
 local ok,err=pcall(function()
  local vehicle=be:getPlayerVehicle(0);local shifts=require('hotw/shiftAnimation');local spec=vehicles[vehicleIndex]
  if spec.observerOnly and stage>=3 and elapsed-renewAt>1 then
   vehicle:queueLuaCommand("extensions.hotw_shiftEvents.renew()");renewAt=elapsed
  end
  if stage==0 and elapsed>4 then freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json');nextStage(1)
  elseif stage==1 and elapsed-at>20 and vehicle then
   cases=spec.modes or{{'D',2},{'N',0},{'R',-1},{'P',1},{'N',0}}
   index=1;minRatio,maxRatio=math.huge,-math.huge
   core_vehicles.replaceVehicle(spec.model,{config='vehicles/'..spec.model..'/'..spec.config..'.pc'});nextStage(2)
  elseif stage==2 and elapsed-at>8 then
   if spec.observerOnly then
    vehicle:queueLuaCommand("extensions.load('hotw_shiftEvents');extensions.hotw_shiftEvents.renew()")
    local target=require('hotw/shifterTarget');target.bind(core_vehicle_manager.getVehicleData(vehicle:getID()).vdata)
    assert(target.isPresent(),'Physical CVT selector missing: '..spec.model)
   else
    assert(require('hotw/fullBodyRenderer').isDrawing(),'Driver missing: '..spec.model)
    local target=shifts.diagnostics().target
    assert(target.present and(not spec.key or target.key==spec.key),'CVT lever missing: '..spec.model)
   end
   vehicle:queueLuaCommand("controller.mainController.setGearboxMode('realistic');input.event('parkingbrake',1,1);input.event('brake',1,1);electrics.setIgnitionLevel(0);controller.mainController.shiftToGearIndex(0)")
   nextStage(3)
  elseif stage==3 and elapsed-at>2 then
   events=bridgeStarts;actorEvents=shifts.diagnostics().events;active=false;queried=false;result.latest=nil
   vehicle:queueLuaCommand('controller.mainController.shiftToGearIndex('..cases[index][2]..')');nextStage(4)
  elseif stage==4 then
   local d=shifts.diagnostics()
   if (d.left=='lever'or d.right=='lever')and d.stage=='hold'and d.weight==1 and d.contactError and d.contactError<.0001 then
    active=true;nativeHand(d.leverSide)
   end
   if elapsed-at>.7 and not queried then sample(vehicle);queried=true end
   if elapsed-at>1.6 and result.latest then
    assert(result.latest.kind=='cvtGearbox'and tostring(result.latest.gear):match('^([PRNDSM])')==cases[index][1],'Real selector did not enter '..cases[index][1]..': '..jsonEncode(result.latest))
    assert(bridgeStarts==events+1,'CVT selector missing/duplicate event: '..spec.model..' '..cases[index][1])
    if not spec.observerOnly then
     assert(active and d.events==actorEvents+1,'CVT hand gesture missing: '..spec.model)
     assert(not d.left and not d.right,'Hand did not return to wheel')
    end
    result.checks[#result.checks+1]={model=spec.model,config=spec.config,mode=cases[index][1],hand=not spec.observerOnly and d.leverSide or nil,events=bridgeStarts-events,native=true,observerOnly=spec.observerOnly,contactError=not spec.observerOnly and d.contactError or nil}
    index=index+1
    if cases[index]then nextStage(3);at=elapsed-2 else
     vehicle:queueLuaCommand("controller.mainController.shiftToGearIndex(2)");nextStage(5)
    end
   end
  elseif stage==5 and elapsed-at>2 then
   events=bridgeStarts
   vehicle:queueLuaCommand("electrics.setIgnitionLevel(3);input.event('parkingbrake',0,1);input.event('brake',0,1);input.event('throttle',.65,1)")
   sampleAt=0;nextStage(7)
  elseif stage==7 then
   if elapsed-sampleAt>.3 then sample(vehicle);sampleAt=elapsed end
   assert(bridgeStarts==events,'Continuous CVT operation emitted a shift')
   if elapsed-at>9 then
    assert(maxRatio-minRatio>.05,'CVT ratio did not vary in driving test: '..jsonEncode(result.latest))
    result.checks[#result.checks+1]={model=spec.model,config=spec.config,continuousCVT=true,minRatio=minRatio,maxRatio=maxRatio,extraEvents=0,observerOnly=spec.observerOnly}
    vehicleIndex=vehicleIndex+1
    if vehicles[vehicleIndex]then nextStage(1);at=elapsed-20 else result.finished=true;result.success=true end
   end
  end
  assert(elapsed<300,'CVT native regression timed out')
 end)
 if not ok then result.finished=true;result.error=tostring(err);result.stage=stage end
 if result.finished then jsonWriteFile('/settings/hotw_hand_anchor_result.json',result,true)end
end
return M
