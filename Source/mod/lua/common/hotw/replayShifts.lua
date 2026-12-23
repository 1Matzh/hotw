-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Replays restore native prop values, not vehicle-Lua extension callbacks.
-- One invisible prop carries the live observer's transaction, including its
-- hold/release phases. Older recordings can use their physical lever props.
local function newInstance(require,player)
local M={}
local vehicle,signal,sources,time,file,playing,last,token,started
local legacySerial=0
local kinds={[1]='lever',[2]='paddle',[3]='sequential'}
local phases={[0]='prepare',[1]='begin',[2]='hold',[3]='end'}
local leverFuncs={hPatternAxisX=true,hPatternAxisY=true,columnAxisX=true,columnAxisY=true,
  dualAxisX=true,dualAxisY=true,sequentialLeverY=true,gearModeIndex=true,gear_A=true,gear_M=true,
  gear_x=true,gear_y=true}
local function finite(v)return type(v)=='number'and v==v and math.abs(v)<math.huge end
function M.active()return core_replay and core_replay.state and core_replay.state.state=='playback'end
function M.reset()vehicle,signal,sources,time,file,playing,last,token,started=nil,nil,nil,nil,nil,nil,nil,nil,nil end
function M.bind(owner,data)
  vehicle=owner;signal=nil;sources={}
  for _,p in pairs(data.props or{})do
    if p.hotwReplaySignal==1 and p.pid~=nil then signal=p.pid
    elseif not p.disabled and p.pid~=nil then
      local name=(p.originalMesh or p.mesh or''):lower()
      local direction=name:find('paddle',1,true)and((name:find('left',1,true)or name:match('_l$'))and -1 or(name:find('right',1,true)or name:match('_r$'))and 1)
      if p.func=='steering'then direction=nil end
      if leverFuncs[p.func]or direction then
        sources[#sources+1]={pid=p.pid,direction=direction,kind=p.func=='sequentialLeverY'and'sequential'or'lever'}
      end
    end
  end
end
local function value(pid,func)
  local p=vehicle and vehicle:getProp(pid)
  local v=require('hotw/propSignals').getValue(vehicle,p,func)
  return finite(v)and v or nil
end
local function decode(v)
  if v then v=v%4194304 end
  if not v or v<32 or math.abs(v-math.floor(v+.5))>.001 then return end -- interpolated transition
  v=math.floor(v+.5)
  local t=math.floor(v/32);local code=v%32
  local kind=kinds[math.floor(code/8)];local phase=phases[code%4]
  if kind and phase then return kind,code%8>=4 and 1 or -1,t,phase end
end
function M.update(dt,emit)
  if not M.active()then
    local changed=playing==true
    playing=false;time=nil;file=nil;last=nil;token=nil;started=false
    return dt,changed
  end
  local state=core_replay.state
  local now=state.framePositionSeconds or state.positionSeconds
  local delta=finite(now)and time and now-time or nil
  local changed=not playing or file~=state.loadedFile or not delta or delta<0 or delta>math.max(.25,(dt or 0)*4)
  playing=true;time=now;file=state.loadedFile
  local raw=signal and value(signal,'hotwShiftReplay')
  if changed then
    last=raw;token=nil;started=false
    local _,_,id=decode(raw);token=id
    for _,s in ipairs(sources or{})do s.value=value(s.pid)end
    return 0,true
  end
  if state.paused or delta<=0 then return 0,false end
  if signal then
    local kind,direction,id,phase=decode(raw)
    if kind then
      if raw~=last then
        -- Fast playback can skip the begin/hold frames. A new transaction
        -- still gets one gesture; seeks already baseline the token above.
        local fresh=id~=token
        if fresh then emit(kind,direction,id,phase=='prepare'and'prepare'or'begin');token=id;started=true end
        if phase~='begin'and not(fresh and phase=='prepare')and(phase~='prepare'or started)then emit(kind,direction,id,phase)end
        last=raw
      elseif phase~='end'and id==token and(phase~='prepare'or started)then emit(kind,direction,id,phase=='prepare'and'prepare'or'hold')end
    end
  else
    local moving,direction,kind=false,1,'lever'
    for _,s in ipairs(sources or{})do
      local v=value(s.pid);local previous=s.value;s.value=v
      if v and previous and math.abs(v-previous)>.001 then
        if s.direction then
          if previous<=.01 and v>.01 then emit('paddle',s.direction,nil,'begin')end
        else moving=true;direction=v>previous and 1 or -1;kind=s.kind end
      end
    end
    if moving then
      if not token then legacySerial=legacySerial+1;token='legacy:'..legacySerial;emit(kind,direction,token,'begin')end
      emit(kind,direction,token,'hold');last=0
    elseif token then
      last=(last or 0)+delta
      if last>.18 then emit(kind,direction,token,'end');token=nil end
    end
  end
  return delta,false
end
function M.diagnostics()return {playing=playing==true,source=signal and'recorded events'or'native props'}end
return M
end
local instance=newInstance(require,0)
instance.newInstance=newInstance
return instance
