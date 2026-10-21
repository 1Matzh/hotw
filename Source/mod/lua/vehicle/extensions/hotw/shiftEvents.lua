-- Vehicle-local observation only: never replace gearbox/input functions.
local M={}
local lease=0
local previous,previousMode,gearbox,kind
local resolved=false
function M.renew() lease=5 end
function M.onReset() previous=nil;previousMode=nil;gearbox=nil;kind=nil;resolved=false end
function M.updateGFX(dt)
  lease=lease-(dt or 0)
  if lease<=0 then previous=nil;previousMode=nil;return end
  if not resolved then
    resolved=true
    local devices=powertrain.getDevicesByCategory('gearbox') or {}
    for _,device in pairs(devices) do
      if device.type=='manualGearbox' or device.type=='sequentialGearbox' or device.type=='dctGearbox' or device.type=='automaticGearbox' then
        gearbox=device;kind=device.type;break
      end
    end
  end
  local values=electrics.values
  local gear=values.gearIndex
  if type(gear)~='number' then previous=nil;previousMode=nil;return end
  local mode=tostring(values.gear or ''):match('^([PRNDSM])')
  local old,oldMode=previous,previousMode;previous=gear;previousMode=mode
  if not gearbox or old==nil then return end
  local manual=kind=='manualGearbox' or kind=='sequentialGearbox'
  local selector=not manual and oldMode and mode and oldMode~=mode
  if not selector and (gear==old or gear==0) then return end
  -- D/S changes happen without a driver's paddle gesture. Only manual mode
  -- on automatic/DCT gearboxes animates paddles; initial state never shifts.
  if not selector and not manual and mode~='M' then return end
  local animation=(selector or kind=='manualGearbox') and 'lever' or kind=='sequentialGearbox' and 'sequential' or 'paddle'
  local direction=gear>old and 1 or -1
  obj:queueGameEngineLua(string.format("if extensions.hotw then extensions.hotw.onShiftEvent(%d,'%s',%d) end",obj:getID(),animation,direction))
end
return M
