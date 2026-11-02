-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Native regression, present only in the temporary validation archive.
local M={};M.dependencies={'hotw'}
local request,stage,elapsed,at=nil,0,0,0
local result={finished=false,success=false,checks={}}
local cases={{'paddle',1,'R','up'},{'paddle',-1,'L','down'}}
local index,baseline,events,activeSeen=1,nil,nil,false
local function write()jsonWriteFile('/settings/hotw_hand_anchor_result.json',result,true)end
local function nextStage(n)stage=n;at=elapsed end
function M.uiResult(value)result.ui=value end
function M.gearState(value)result.gtivGearState=value end
function M.onExtensionLoaded()
  request=jsonReadFile('/settings/hotw_hand_anchor_request.json');FS:removeFile('/settings/hotw_hand_anchor_request.json')
  if not request or request.expires<os.time() then request=nil end
end
local function hand(side)
  local raw,expected=require('hotw/fullBodyRenderer').getNativeHand(side)
  assert(raw and expected,'Missing native hand')
  local values={};for v in raw:gmatch('%S+') do values[#values+1]=tonumber(v) end
  assert(#values==7,'Native transform unavailable')
  assert((vec3(values[1],values[2],values[3])-vec3(expected[4],expected[8],expected[12])):length()<.002,'Native/calculated pose mismatch')
  return vec3(values[1],values[2],values[3])
end
function M.onUpdate(dtReal)
  if not request or result.finished then return end
  elapsed=elapsed+(dtReal or 0)
  local ok,err=pcall(function()
    local shifts=require('hotw/shiftAnimation')
    local renderer=require('hotw/fullBodyRenderer')
    if stage==0 and elapsed>4 then freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json');nextStage(1)
    elseif stage==1 and elapsed-at>20 and be:getPlayerVehicle(0) then core_vehicles.replaceVehicle('scintilla',{});nextStage(2)
    elseif stage==2 and elapsed-at>12 then
      assert(renderer.isDrawing(),'Driver failed to load')
      be:getPlayerVehicle(0):queueLuaCommand("electrics.setIgnitionLevel(0);input.event('parkingbrake',1,1);input.event('steering',0,1)")
      nextStage(3)
    elseif stage==3 and elapsed-at>2 then
      baseline={L=hand('L'),R=hand('R')};events=shifts.diagnostics().events
      local case=cases[index]
      shifts.event(be:getPlayerVehicle(0):getID(),case[1],case[2]);activeSeen=false;nextStage(4)
    elseif stage==4 then
      local case=cases[index];local d=shifts.diagnostics()
      local active=case[3]=='L' and d.left or d.right
      if active==case[4] then activeSeen=true end
      hand('L');hand('R')
      if elapsed-at>1.1 then
        assert(activeSeen,'Shift animation never became active')
        assert(d.events==events+1,'Event count mismatch')
        for _,side in ipairs({'L','R'}) do assert((hand(side)-baseline[side]):length()<.003,'Hand did not return to wheel') end
        result.checks[#result.checks+1]={kind=case[1],direction=case[2],hand=case[3],native=true}
        index=index+1
        if cases[index] then nextStage(3) else
          -- Check real vehicle-Lua/GE messaging, not just the renderer API.
          events=d.events
          be:getPlayerVehicle(0):queueLuaCommand("local e=extensions.hotw_shiftEvents; assert(e); local g,n=electrics.values.gearIndex,electrics.values.gear; e.onReset();e.renew();electrics.values.gearIndex=1;electrics.values.gear='M1';e.updateGFX(0);electrics.values.gearIndex=2;electrics.values.gear='M2';e.updateGFX(0);electrics.values.gearIndex=g;electrics.values.gear=n;e.onReset()")
          nextStage(5)
        end
      end
    elseif stage==5 and elapsed-at>1.5 then
      assert(shifts.diagnostics().events>events,'Vehicle bridge did not deliver a shift')
      result.checks[#result.checks+1]={bridge=true}
      events=shifts.diagnostics().events
      be:getPlayerVehicle(0):queueLuaCommand("local e=extensions.hotw_shiftEvents;local g,n=electrics.values.gearIndex,electrics.values.gear;e.onReset();e.renew();electrics.values.gearIndex=0;electrics.values.gear='N';e.updateGFX(0);electrics.values.gearIndex=1;electrics.values.gear='D';e.updateGFX(0);electrics.values.gearIndex=0;electrics.values.gear='N';e.updateGFX(0);electrics.values.gearIndex=-1;electrics.values.gear='R';e.updateGFX(0);electrics.values.gearIndex=g;electrics.values.gear=n;e.onReset()")
      nextStage(6)
    elseif stage==6 and elapsed-at>2 then
      local d=shifts.diagnostics()
      assert(d.events==events+(d.target.present and 3 or 0),'Selector events must require a physical lever')
      result.checks[#result.checks+1]={automaticSelector=true}
      core_vehicles.replaceVehicle('bolide',{});nextStage(7)
    elseif stage==7 and elapsed-at>12 then
      assert(renderer.isDrawing(),'Bolide driver missing')
      assert(shifts.diagnostics().target.node,'Bolide shifter node not resolved')
      shifts.event(be:getPlayerVehicle(0):getID(),'lever',1);activeSeen=false;nextStage(8)
    elseif stage==8 then
      local d=shifts.diagnostics()
      if d.contactError then assert(d.contactError<.0001,'IK palm missed contact: '..tostring(d.contactError));activeSeen=true;hand(d.leverSide) end
      if elapsed-at>1.1 then
        assert(activeSeen,'IK contact was never validated')
        assert(not d.left and not d.right,'IK animation stopped updating')
        result.checks[#result.checks+1]={leverIK=true,target=d.target,error=d.contactError}
        renderer.reset();nextStage(9)
      end
    elseif stage==9 and elapsed-at>1 then
      assert(renderer.isDrawing(),'Driver did not recover after IK reset')
      hand('L');hand('R')
      core_vehicles.replaceVehicle('etkc',{config=jsonReadFile('/hotw/testing/etk-sequential.pc')});nextStage(10)
    elseif stage==10 and elapsed-at>12 then
      assert(renderer.isDrawing(),'ETK driver not loaded')
      result.etkTarget=shifts.diagnostics().target
      assert(shifts.diagnostics().sequentialLever,'ETK sequential lever not classified')
      assert(result.etkTarget.offset and result.etkTarget.offset[3]>.14,'ETK knob centre not resolved')
      be:getPlayerVehicle(0):queueLuaCommand("controller.mainController.setGearboxMode('realistic');input.event('clutch',1,1);controller.mainController.shiftToGearIndex(1)")
      nextStage(11)
    elseif stage==11 and elapsed-at>2 then
      events=shifts.diagnostics().events;activeSeen=false
      be:getPlayerVehicle(0):queueLuaCommand("controller.mainController.shiftUpOnDown();controller.mainController.shiftUpOnUp()")
      nextStage(12)
    elseif stage==12 then
      local d=shifts.diagnostics()
      if d.left=='lever' or d.right=='lever' then activeSeen=true end
      if elapsed-at>1.5 then
        assert(d.events>events and activeSeen,'Real ETK sequential upshift did not animate the arm')
        assert(d.contactError and d.contactError<.0001,'ETK hand contact missing')
        result.checks[#result.checks+1]={etkSequential=true,error=d.contactError,target=d.target}
        guihooks.trigger('HotwVisibilityOptionsTest');nextStage(13)
      end
    elseif stage==13 and result.ui then
      assert(result.ui.success,jsonEncode(result.ui))
      nextStage(14)
    elseif stage==13 and elapsed-at>30 then error('Visibility UI did not report')
    elseif stage==14 and elapsed-at>1.5 then
      local d=renderer.diagnostics()
      assert(math.abs(d.headYaw)<.1 and math.abs(d.headPitch)<.1,'Disabled head movement did not settle')
      local v=be:getPlayerVehicle(0);local data=core_vehicle_manager.getVehicleData(v:getID()).vdata
      local count=0
      local path
      for _,seat in ipairs(gameplay_seatOccupants.getSeats(v:getID())) do if seat.isDriver then path=seat.partPath end end
      result.occupantVisibility={}
      for _,mesh in pairs(data.flexbodies or {}) do
        if (mesh.originalMesh or mesh.mesh)=='character_torso' then
          result.occupantVisibility[#result.occupantVisibility+1]={path=mesh.partPath,alpha=v:getMeshAlpha(mesh.mesh),driver=mesh.partPath==path}
          if mesh.partPath==path then assert(v:getMeshAlpha(mesh.mesh)>0,'Official driver torso still hidden');count=count+1 end
        end
      end
      assert(count>0,'No official driver to verify')
      result.checks[#result.checks+1]={visibilityOptions=true,headMovementOff=true}
      core_vehicles.replaceVehicle('etkc',{config='vehicles/etkc/race_DCT.pc'});nextStage(15)
    elseif stage==15 and elapsed-at>12 then
      local data=core_vehicle_manager.getVehicleData(be:getPlayerVehicle(0):getID()).vdata
      local d=shifts.diagnostics()
      assert(d.target.present and d.target.prop,'GT-IV DCT selector missing')
      events=d.events;activeSeen=false
      be:getPlayerVehicle(0):queueLuaCommand("controller.mainController.setGearboxMode('realistic');controller.mainController.shiftToGearIndex(2)")
      nextStage(16)
    elseif stage==16 then
      local d=shifts.diagnostics()
      if d.left=='lever' or d.right=='lever' then activeSeen=true end
      if elapsed-at>2 then
        assert(activeSeen,'GT-IV DCT selector gesture missing')
        result.checks[#result.checks+1]={gtivDCTSelector=true,target=d.target}
        be:getPlayerVehicle(0):queueLuaCommand("controller.mainController.shiftToGearIndex(6);electrics.setIgnitionLevel(3);input.event('parkingbrake',0,1);input.event('throttle',.55,1)");nextStage(17)
      end
    elseif stage==17 and elapsed-at>4 then
      activeSeen=false;events=shifts.diagnostics().events
      be:getPlayerVehicle(0):queueLuaCommand("controller.mainController.shiftUpOnDown();controller.mainController.shiftUpOnUp()")
      nextStage(18)
    elseif stage==18 then
      local d=shifts.diagnostics()
      if (d.hasPaddles and d.right=='up') or (not d.hasPaddles and (d.left=='lever' or d.right=='lever')) then activeSeen=true end
      if elapsed-at>1 and not result.gtivGearState then
        be:getPlayerVehicle(0):queueLuaCommand("obj:queueGameEngineLua('extensions.hotwHandAnchorTest.gearState('..serialize({gear=electrics.values.gear,index=electrics.values.gearIndex,rpm=electrics.values.rpm,speed=electrics.values.wheelspeed})..')')")
      end
      if elapsed-at>2 then
        assert(d.events>events and activeSeen,'GT-IV DCT manual shift did not use its installed control: '..jsonEncode(d)..' gear='..jsonEncode(result.gtivGearState))
        result.checks[#result.checks+1]={gtivManualShift=true,paddles=d.hasPaddles}
        result.finished=true;result.success=true;write()
      end
    end
    assert(elapsed<260,'Native shift regression timed out')
  end)
  if not ok then result.finished=true;result.error=tostring(err);result.stage=stage;write() end
end
return M
