-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={};M.dependencies={'hotw'}
local elapsed,stage,at=0,0,0
local result={finished=false,success=false}
local request,lease
local function nextStage(n)stage=n;at=elapsed end
local function capture(n)screenshot.doScreenshot(nil,nil,'/settings/hotw_interface_'..n,'png')end
function M.onExtensionLoaded()
  request=jsonReadFile('/settings/hotw_hand_anchor_request.json');FS:removeFile('/settings/hotw_hand_anchor_request.json')
  if not request or request.expires<os.time()then request=nil end
end
function M.onUpdate(dt)
  if not request or result.finished then return end
  elapsed=elapsed+(dt or 0)
  local ok,err=pcall(function()
    local vehicle=be:getPlayerVehicle(0)
    if stage==0 and elapsed>4 then freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json');nextStage(1)
    elseif stage==1 and elapsed-at>20 and vehicle then core_vehicles.replaceVehicle('etkc',{config=jsonReadFile('/hotw/testing/etk-sequential.pc')});nextStage(2)
    elseif stage==2 and elapsed-at>12 then
      lease=require('hotw/leverSettings').open().session;assert(lease)
      require('hotw/leverSettings').preview(lease,{lever={position={0,0,0},rotation={0,0,0},gripRotation={0,0,0}}})
      local p=require('hotw/uiSettings').state();p.debug={enabled=true,mask=true,targets=false,skeleton=false,values=false,wheel=false};require('hotw/uiSettings').apply(p)
      settings.setValue('PostFXMotionBlurEnabled',true);settings.setValue('PostFXMotionBlurPlayerVehicle',true)
      nextStage(3)
    elseif stage==3 and elapsed-at>1 then capture('lever_mask_overlay');result.enabled=require('hotw/motionBlurMask').diagnostics();nextStage(4)
    elseif stage==4 and elapsed-at>1 then settings.setValue('PostFXMotionBlurEnabled',false);nextStage(5)
    elseif stage==5 and elapsed-at>1 then capture('mask_debug_off');result.disabled=require('hotw/motionBlurMask').diagnostics();nextStage(6)
    elseif stage==6 and elapsed-at>1 then
      require('hotw/leverSettings').close(lease,false);result.finished=true;result.success=true
    end
    assert(elapsed<100,'Overlay test timed out')
  end)
  if not ok then result.finished=true;result.error=tostring(err);result.stage=stage end
  if result.finished then jsonWriteFile('/settings/hotw_hand_anchor_result.json',result,true)end
end
return M
