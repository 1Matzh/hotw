-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Expiring native-only UI regression. Not included in the normal package.
local M={}
local elapsed,stage,at=0,0,0
local result={finished=false,success=false}
function M.uiResult(value)
  result.ui=value;at=elapsed
  if value.success then
    result.grips={};core_vehicles.replaceVehicle('scintilla');stage=6
  else
    result.success=false;result.finished=true
    jsonWriteFile('/settings/hotw_tab_navigation_result.json',result,true);stage=3
  end
end
function M.onUpdate(dt)
  elapsed=elapsed+(dt or 0)
  local ok,err=pcall(function()
    if stage==0 and elapsed>5 then
      freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json');stage=1;at=elapsed
    elseif stage==1 and elapsed-at>15 and be:getPlayerVehicle(0) then
      core_vehicles.replaceVehicle('bolide',{config='350'});stage=5;at=elapsed
    elseif stage==5 and elapsed-at>10 then
      local physics=require('hotw/headPhysics').diagnostics()
      assert(physics.source=='inertia','Damped inertial physics not bound: '..tostring(physics.source))
      result.headPhysics={source=physics.source,initial={},maxMotion=0}
      for i=1,9 do result.headPhysics.initial[i]=physics.rotation[i]end
      be:getPlayerVehicle(0):queueLuaCommand("electrics.setIgnitionLevel(2);input.event('parkingbrake',0,1);controller.mainController.setState({grb_bhv='arcade',grb_mde='D'});input.event('throttle',.65,1)")
      stage=11;at=elapsed
    elseif stage==12 then
      guihooks.trigger('HotwTabNavigationTest');stage=2;at=elapsed
    elseif stage==2 and elapsed-at>120 then error('Native UI regression timed out')
    elseif stage==6 and elapsed-at>8 then
      assert(require('hotw/shiftAnimation').hasPaddles(),'Native Scintilla paddles not detected')
      be:getPlayerVehicle(0):queueLuaCommand("controller.mainController.setState({grb_bhv='realistic',grb_mde='D'})");stage=7;at=elapsed
    elseif(stage==7 or stage==8 or stage==9)and elapsed-at>1 then
      local renderer=require('hotw/fullBodyRenderer');local state=require('hotw/shiftAnimation').diagnostics()
      local expected=stage==8
      assert(renderer.isDrawing(),'Native actor disappeared')
      assert(not jsonReadFile('/hotw/rigged/shifts.json').wheelGrip,'Closed hand pose still packaged')
      result.grips[#result.grips+1]={mode=expected and'M'or'D',grip='open',builds=renderer.diagnostics().builds}
      if stage==7 then be:getPlayerVehicle(0):queueLuaCommand("controller.mainController.setState({grb_mde='M1'})");stage=8
      elseif stage==8 then be:getPlayerVehicle(0):queueLuaCommand("controller.mainController.setState({grb_mde='D'})");stage=9
      else core_vehicles.replaceVehicle('bolide',{config='350'});stage=10 end
      at=elapsed
    elseif stage==10 and elapsed-at>8 then
      assert(not require('hotw/shiftAnimation').hasPaddles(),'Paddles leaked to non-paddle vehicle')
      assert(require('hotw/fullBodyRenderer').isDrawing(),'Non-paddle driver unavailable')
      assert(result.grips[1].builds==result.grips[2].builds and result.grips[2].builds==result.grips[3].builds,'Mode change rebuilt native actor')
      result.success=true;result.finished=true;jsonWriteFile('/settings/hotw_tab_navigation_result.json',result,true);stage=3;at=elapsed
    elseif stage==11 then
      local vehicle=be:getPlayerVehicle(0)
      local r=require('hotw/headPhysics').diagnostics().rotation
      for i=1,9 do result.headPhysics.maxMotion=math.max(result.headPhysics.maxMotion,math.abs(r[i]-result.headPhysics.initial[i]))end
      if elapsed-at>2 then
        assert(result.headPhysics.maxMotion>.005,'Vehicle acceleration did not reach rendered head physics')
        local native,pose=require('hotw/fullBodyRenderer').getNativeHead()
        assert(type(native)=='string'and #native>0 and pose,'Native head pose unavailable')
        local values={};for value in native:gmatch('%S+')do values[#values+1]=assert(tonumber(value))end
        assert(#values==7,'Malformed native head transform')
        result.headPhysics.nativeError=(vec3(values[1],values[2],values[3])-vec3(pose[4],pose[8],pose[12])):length()
        assert(result.headPhysics.nativeError<.002,'Native head position differs from solved pose')
        result.headPhysics.nativePose=native
        vehicle:queueLuaCommand([[input.event('throttle',0,1);input.event('brake',1,1)]])
        stage=12;at=elapsed
      end
    elseif stage==3 and elapsed-at>2 then shutdown(0);stage=4 end
    if elapsed>260 and not result.finished then error('Native regression timed out')end
  end)
  if not ok then
    result.error=tostring(err);result.finished=true
    jsonWriteFile('/settings/hotw_tab_navigation_result.json',result,true)
    stage=3;at=elapsed
  end
end
return M
