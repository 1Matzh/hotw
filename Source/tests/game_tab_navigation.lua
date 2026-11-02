-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Expiring native-only UI regression. Not included in the normal package.
local M={}
local elapsed,stage,at=0,0,0
local result={finished=false,success=false}
function M.uiResult(value)
  result.ui=value;result.success=value.success==true;result.finished=true
  jsonWriteFile('/settings/hotw_tab_navigation_result.json',result,true)
  at=elapsed;stage=3
end
function M.onUpdate(dt)
  elapsed=elapsed+(dt or 0)
  local ok,err=pcall(function()
    if stage==0 and elapsed>5 then
      freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json');stage=1;at=elapsed
    elseif stage==1 and elapsed-at>15 and be:getPlayerVehicle(0) then
      core_vehicles.replaceVehicle('bolide',{config='350'});stage=5;at=elapsed
    elseif stage==5 and elapsed-at>10 then
      guihooks.trigger('HotwTabNavigationTest');stage=2;at=elapsed
    elseif stage==2 and elapsed-at>120 then error('Native UI regression timed out')
    elseif stage==3 and elapsed-at>2 then shutdown(0);stage=4 end
    if elapsed>200 and not result.finished then error('Native regression timed out')end
  end)
  if not ok then
    result.error=tostring(err);result.finished=true
    jsonWriteFile('/settings/hotw_tab_navigation_result.json',result,true)
    stage=3;at=elapsed
  end
end
return M
