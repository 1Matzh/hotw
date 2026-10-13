-- Follow the actual animated pads, never the vehicle root or an input proxy.
local M={}
local contacts,overrides,binding
local m=require('hotw/clipIK').rigMath
local function dot(a,b) return a[1]*b[1]+a[2]*b[2]+a[3]*b[3] end
local function unit(v) local n=m.length(v); if n<1e-8 then return nil end; return m.scale(v,1/n) end
local function finite(v)
  return type(v)=='number' and v==v and math.abs(v)<1e6
end
local function vector(v)
  return type(v)=='table' and finite(v[1]) and finite(v[2]) and finite(v[3])
end
local function valid(c)
  if type(c)~='table' or not vector(c.position) or not vector(c.normal) or not vector(c.forward) then return false end
  local normal,forward=unit(c.normal),unit(c.forward)
  return normal and forward and math.abs(dot(normal,forward))<.95
end
local function load()
  if contacts then return end
  contacts=(jsonReadFile('/hotw/pedalContacts.json') or {}).pedals or {}
  local file=FS:fileExists('/settings/hotw/pedals.json') and jsonReadFile('/settings/hotw/pedals.json')
  overrides=type(file)=='table' and type(file.pedals)=='table' and file.pedals or {}
end
function M.reset() binding=nil end
function M.clear() binding,contacts,overrides=nil,nil,nil end
local function select(data)
  load()
  local selected={}
  for _,p in pairs(data.props or {}) do
    local signal=p.func
    local name=p.originalMesh or p.mesh
    if type(name)=='string' and (signal=='throttle' or signal=='brake' or signal=='clutch') and p.pid~=nil and not p.disabled and not p.hidden then
      local c=p.hotwPedalContact or overrides[name] or contacts[name]
      if valid(c) then
        local score=name:find('_pad',1,true) and 2 or 1
        local id=tostring(name)..':'..tostring(p.pid)
        local old=selected[signal]
        if not old or score>old.score or (score==old.score and id<old.id) then
          selected[signal]={pid=p.pid,contact=c,mesh=name,score=score,id=id}
        end
      end
    end
  end
  return selected
end
local function target(vehicle,p,origin,inverse)
  if not p then return end
  -- Resolve fresh native handles; a reset may reuse the ID with a new prop.
  local obj=vehicle:getProp(p.pid)
  if not obj then return end
  local live=obj:getLiveTransformWorld()
  local pivot=live:getColumn(3)
  if pivot:squaredLength()<.0001 then return end -- replay/spawn placeholder
  local rotation=quat(live:toQuatF())
  local position=pivot+vehicle:getPosition()+rotation*vec3(p.contact.position)
  local normal=inverse*(rotation*vec3(p.contact.normal))
  local forward=inverse*(rotation*vec3(p.contact.forward))
  local localPosition=inverse*(position-origin)
  local value=tonumber(obj:getDataValue()) or 0
  return {position={localPosition.x,localPosition.y,localPosition.z},
    normal=unit({normal.x,normal.y,normal.z}),forward=unit({forward.x,forward.y,forward.z}),
    value=math.max(0,math.min(1,value)),mesh=p.mesh}
end
local function blend(a,b,t)
  local weight=t*t*(3-2*t)
  return {position=m.add(m.scale(a.position,1-weight),m.scale(b.position,weight)),
    normal=unit(m.add(m.scale(a.normal,1-weight),m.scale(b.normal,weight))) or a.normal,
    forward=unit(m.add(m.scale(a.forward,1-weight),m.scale(b.forward,weight))) or a.forward,
    mesh=t==0 and a.mesh or t==1 and b.mesh or 'transfer',transfer=t}
end
function M.update(vehicle,data,origin,inverse,dt)
  if not binding or binding.owner~=vehicle:getID() or binding.data[1]~=data then
    binding={owner=vehicle:getID(),data=setmetatable({data},{__mode='v'}),props=select(data)}
  end
  local pads={}
  for signal,p in pairs(binding.props) do pads[signal]=target(vehicle,p,origin,inverse) end
  local throttle,brake=pads.throttle,pads.brake
  local desired=brake and ((brake.value>(binding.braking and .01 or .03)) or not throttle) or false
  binding.braking=desired
  local replay=core_replay and core_replay.state
  if replay and replay.state=='playback' then
    local time=replay.framePositionSeconds or replay.positionSeconds
    if finite(time) then
      local elapsed=binding.replayTime and time-binding.replayTime
      if binding.replayFile~=replay.loadedFile or not elapsed or elapsed<0 or elapsed>.25 then binding.mix=nil
      else dt=elapsed end
      binding.replayTime,binding.replayFile=time,replay.loadedFile
    end
  else binding.replayTime,binding.replayFile=nil,nil end
  if binding.mix==nil then binding.mix=desired and 1 or 0 end
  local goal=desired and 1 or 0
  local step=math.max(0,math.min(.25,dt or 0))/.14
  if goal>binding.mix then binding.mix=math.min(goal,binding.mix+step)
  else binding.mix=math.max(goal,binding.mix-step) end
  local right
  if throttle and brake then right=blend(throttle,brake,binding.mix)
  else right=throttle or brake end
  return {L=pads.clutch,R=right,pads=pads,braking=desired}
end
return M
