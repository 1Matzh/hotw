-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Development-only: original automatic discovery, notice and silent cached reset.
local M={}
local request,stage,elapsed,at=nil,0,0,0
local result={finished=false,success=false,notices={},closed=0}
local originalTrigger
local function nextStage(n) stage=n;at=elapsed end
local function body() return require('hotw/fullBodyRenderer').diagnostics() end
local function nativeFeet()
  local renderer=require('hotw/fullBodyRenderer');local data=body()
  assert(data.actorCount==1 and data.drawing,'Driver is not drawing')
  for _,side in ipairs({'L','R'}) do
    local text,expected=renderer.getNativeFoot(side);local numbers={}
    for value in text:gmatch('%S+') do numbers[#numbers+1]=assert(tonumber(value)) end
    assert(#numbers==7 and (vec3(numbers[1],numbers[2],numbers[3])-vec3(expected[4],expected[8],expected[12])):length()<.002,'Native foot differs from pose')
    assert((vec3(data.feet[side].contact)-vec3(data.feet[side].target)):length()<.002,'Toe left its pedal')
  end
  return data
end
function M.onExtensionLoaded()
  local path='/settings/hotw_hand_anchor_request.json'
  request=jsonReadFile(path);FS:removeFile(path)
  if not request or not request.expires or request.expires<os.time() then request=nil;return end
  FS:removeFile('/settings/hotw/pedals.json');require('hotw/pedalTargets').clear()
  originalTrigger=guihooks.trigger
  guihooks.trigger=function(name,value,...)
    if name=='toastrMsg' and type(value)=='table' and value.label=='hotw-pedal-loading' then result.notices[#result.notices+1]=deepcopy(value) end
    if name=='toastrClose' and value=='hotw-pedal-loading' then result.closed=result.closed+1 end
    return originalTrigger(name,value,...)
  end
end
function M.onUpdate(dt)
  if not request or result.finished then return end
  elapsed=elapsed+(dt or 0)
  local ok,err=pcall(function()
    if stage==0 and elapsed>4 then freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json');nextStage(1)
    elseif stage==1 and elapsed-at>20 and be:getPlayerVehicle(0) then
      core_vehicles.replaceVehicle('slivki',{config='/vehicles/slivki/Silvia Spec-R (M).pc'});nextStage(2)
    elseif stage==2 and elapsed-at>15 then
      local data=body();local pads=data.pedals or {}
      if pads.throttle and pads.brake and pads.clutch then
        nativeFeet();assert(#result.notices==1,'Expected one loading notice')
        assert(result.closed==1,'Loading notice did not close')
        assert(result.notices[1].msg:find('FPS',1,true),'Loading notice omitted FPS warning')
        assert(not extensions.hotw.startAutomaticPlacement and not extensions.hotw.setAutomaticPlacement,'Interim automatic hand/options API remains')
        assert(not FS:fileExists('/settings/hotw/pedals.json'),'Discovery wrote a personal calibration')
        result.pedals=deepcopy(pads);result.builds=data.builds
        be:getPlayerVehicle(0):reset();nextStage(3)
      end
    elseif stage==3 and elapsed-at>4 then
      local data=nativeFeet();assert(data.builds==result.builds,'Reset rebuilt the character')
      assert(#result.notices==1 and result.closed==1,'Cached reset repeated the loading notice')
      result.success=true;result.finished=true;result.variant=request.variant
    end
    if elapsed>240 then error('Pedal loading validation timed out at stage '..stage) end
  end)
  if not ok then result.error=tostring(err);result.stage=stage;result.finished=true end
  if result.finished then guihooks.trigger=originalTrigger;jsonWriteFile('/settings/hotw_hand_anchor_result.json',result,true) end
end
function M.onExtensionUnloaded() if originalTrigger then guihooks.trigger=originalTrigger end end
return M
