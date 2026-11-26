-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={dependencies={'hotw'}}
local stage,started,ready=0,os.time(),nil
local pauseChecked=false
local function finish(error)
 jsonWriteFile('/settings/hotw_hub_validation.json',{success=not error,error=error,finished=true,nativePausePreserved=pauseChecked},true);stage=99
end
function M.onUpdate()
 if stage==99 then return end
 local ok,error=pcall(function()
  if stage==0 and os.time()-started>3 then
   freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json',nil,nil,false);stage=1
  elseif stage==1 and os.time()-started>24 then
   core_vehicles.replaceVehicle('etk800',{});ready=os.time();stage=2
  elseif stage==2 and be:getPlayerVehicle(0)and os.time()-ready>6 then
   local ui=require('hotw/uiSettings').state();ui.general.enabled=true;assert(require('hotw/uiSettings').apply(ui).success)
   simTimeAuthority.pause(false)
   simTimeAuthority.pushPauseRequest('ui_pause_home_tab')
   extensions.hotw.setTabInput(false,false)
   assert(simTimeAuthority.getPause(),'HOTW changed the native pause state')
   simTimeAuthority.popPauseRequest('ui_pause_home_tab')
   assert(not simTimeAuthority.getPause(),'Native menu pause did not release')
   pauseChecked=true
   local session=require('hotw/hubBridge').start();assert(session.url:match('^http://127%.0%.0%.1:%d+/hub/#'))
   jsonWriteFile('/settings/hotw_hub_session.json',session,true);ready=os.time();stage=3
  elseif stage==3 then
   local signal=jsonReadFile('/settings/hotw_hub_test_done.json')
   if type(signal)=='table'and signal.success then finish()end
  end
  if os.time()-started>260 then finish('Local Hub test timed out.')end
 end)
 if not ok then finish(tostring(error))end
end
return M
