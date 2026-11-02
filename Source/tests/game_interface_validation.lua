-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Native UI-only regression. The runner restores the user's complete settings.
local M={};M.dependencies={'hotw'}
local request,stage,elapsed,at=nil,0,0,0
local result={finished=false,success=false}
local function nextStage(n)stage=n;at=elapsed end
function M.uiResult(value)result.ui=value end
function M.onExtensionLoaded()
  request=jsonReadFile('/settings/hotw_hand_anchor_request.json')
  FS:removeFile('/settings/hotw_hand_anchor_request.json')
  if not request or request.expires<os.time() then request=nil end
end
function M.onUpdate(dt)
  if not request or result.finished then return end
  elapsed=elapsed+(dt or 0)
  local ok,err=pcall(function()
    if stage==0 and elapsed>4 then
      freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json');nextStage(1)
    elseif stage==1 and elapsed-at>20 and be:getPlayerVehicle(0) then
      core_vehicles.replaceVehicle('etkc',{config=jsonReadFile('/hotw/testing/etk-sequential.pc')});nextStage(2)
    elseif stage==2 and elapsed-at>12 then
      assert(require('hotw/fullBodyRenderer').isDrawing(),'Driver failed to load')
      assert(require('hotw/shiftAnimation').diagnostics().target.present,'ETK gear lever not found')
      guihooks.trigger('HotwVisibilityOptionsTest');nextStage(3)
    elseif stage==3 and result.ui then
      assert(result.ui.success,jsonEncode(result.ui));result.finished=true;result.success=true
    elseif stage==3 and elapsed-at>50 then error('Interface test timed out') end
    assert(elapsed<150,'Native interface regression timed out')
  end)
  if not ok then result.finished=true;result.error=tostring(err);result.stage=stage end
  if result.finished then jsonWriteFile('/settings/hotw_hand_anchor_result.json',result,true) end
end
return M
