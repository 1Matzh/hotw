-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Vehicle-local observation only: never replace gearbox/input functions.
local M={}
local lease=0
local previous,previousMode,gearbox,kind
local resolved=false
local operation,previousBusy,previousTarget,px,py,ps
local serial=0
local hasClutch,clutchHeld=false,false
local function emit(phase)
  -- Integer transaction data is recorded by HOTW's invisible native prop.
  -- Keep tokens small enough to be exact in the engine's float prop value.
  local kind=operation.kind=='lever'and 1 or operation.kind=='paddle'and 2 or 3
  local state=phase=='prepare'and 0 or phase=='begin'and 1 or phase=='hold'and 2 or 3
  electrics.values.hotwShiftReplay=operation.id*32+kind*8+(operation.direction>0 and 4 or 0)+state
  obj:queueGameEngineLua(string.format("if extensions.hotw then extensions.hotw.onShiftEvent(%d,'%s',%d,%d,'%s') end",obj:getID(),operation.kind,operation.direction,operation.id,phase))
end
local function begin(kind,direction,target,preparing)
  serial=serial%65535+1;operation={kind=kind,direction=direction,id=serial,target=target,quiet=0,age=0,pulse=0,clutchControlled=preparing}
  emit(preparing and 'prepare' or 'begin')
end
function M.renew(clutch) lease=5;if clutch~=nil then hasClutch=clutch==true end end
function M.onReset() previous=nil;previousMode=nil;gearbox=nil;kind=nil;resolved=false;operation=nil;previousBusy=nil;previousTarget=nil;px,py,ps=nil,nil,nil;clutchHeld=false;electrics.values.hotwShiftReplay=0 end
function M.updateGFX(dt)
  lease=lease-(dt or 0)
  if lease<=0 then previous=nil;previousMode=nil;operation=nil;previousBusy=nil;clutchHeld=false;electrics.values.hotwShiftReplay=0;return end
  if not resolved then
    resolved=true
    local devices=powertrain.getDevicesByCategory('gearbox') or {}
    for _,device in pairs(devices) do
      if device.type=='manualGearbox' or device.type=='sequentialGearbox' or device.type=='dctGearbox' or device.type=='automaticGearbox' or device.type=='cvtGearbox' then
        gearbox=device;kind=device.type;break
      end
    end
    -- Direct-drive EVs expose their selector through electric motors rather
    -- than a gearbox. Observe P/R/N/D changes using the same lever channel.
    if not gearbox then
      for _,device in pairs(powertrain.getDevicesByCategory('engine')or {})do
        if device.type=='electricMotor'then gearbox=device;kind=device.type;break end
      end
    end
  end
  local values=electrics.values
  local gear=values.gearIndex
  if type(gear)~='number' then previous=nil;previousMode=nil;return end
  local mode=tostring(values.gear or ''):match('^([PRNDSM])')
  local old,oldMode=previous,previousMode;previous=gear;previousMode=mode
  -- This is the driver's input, unlike values.clutch which includes auto-clutch.
  local clutch=tonumber(values.clutch_input)or 0
  local wasClutch=clutchHeld
  clutchHeld=hasClutch and kind=='manualGearbox'and clutch==clutch and clutch<math.huge and clutch>=(wasClutch and .1 or .25)
  local busy=values.isShifting==true or values.isShifting==1
  local wasBusy=previousBusy;previousBusy=busy
  local x,y,s=values.hPatternAxisX or 0,values.hPatternAxisY or 0,values.sequentialLeverY or values.dualAxisY or 0
  local moving=px and(math.abs(x-px)+math.abs(y-py)+math.abs(s-ps)>.001)
  px,py,ps=x,y,s
  if not gearbox or old==nil then return end
  if clutchHeld and not wasClutch and not operation then begin('lever',1,nil,true)end
  if clutchHeld and operation and operation.kind=='lever' then operation.clutchControlled=true end
  local manual=kind=='manualGearbox' or kind=='sequentialGearbox'
  local selector=not manual and oldMode and mode and oldMode~=mode
  local target=tonumber(gearbox.targetGearIndex)
  local predicted=kind=='sequentialGearbox'and target and target~=gear and target~=previousTarget
  previousTarget=target
  if kind=='manualGearbox'and busy and not wasBusy and not operation then begin('lever',1)end
  if predicted then begin('sequential',target>gear and 1 or -1,target)end
  -- D/S changes happen without a driver's paddle gesture. Only manual mode
  -- on automatic/DCT gearboxes animates paddles; initial state never shifts.
  local sequentialNeutral=kind=='sequentialGearbox'and gear==0 and(not busy or not target or target==0)
  if selector or(gear~=old and(gear~=0 or sequentialNeutral)and(manual or mode=='M'))then
    local animation=(selector or kind=='manualGearbox')and'lever'or kind=='sequentialGearbox'and'sequential'or'paddle'
    local absorbed=operation and not selector and(animation=='lever'or operation.target==gear)
    if not absorbed then begin(animation,gear>old and 1 or -1,gear)end
    if operation then operation.quiet=0 end
  end
  if operation then
    local dt=math.max(0,dt or 0)
    operation.age=operation.age+dt;operation.pulse=operation.pulse+dt
    if clutchHeld then operation.age=0 end
    if clutchHeld or busy and manual or moving then operation.quiet=0 else operation.quiet=operation.quiet+dt end
    local released=operation.clutchControlled and not clutchHeld and not busy and not moving
    if released or operation.quiet>.18 or operation.age>2.3 then emit('end');operation=nil
    elseif operation.pulse>=.08 then emit(clutchHeld and 'prepare' or 'hold');operation.pulse=0 end
  end
end
return M
