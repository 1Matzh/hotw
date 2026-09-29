-- In-engine regression: identical shared wheel on pickup and Bolide, +/-90.
local M={}
local time,at,stage,index,steeringLock=0,0,0,1,720
local cases={
  {car='pickup',config='vehicles/pickup/d15_4wd_A.pc',name='pickup_stock'},
  {car='pickup',config='vehicles/pickup/d15_4wd_A.pc',part='pickup_steer_01a',slot='pickup_steer',name='pickup_shared'},
  {car='bolide',config='vehicles/bolide/390gt.pc',part='bolide_steer_01a',slot='bolide_steer',name='bolide_shared'}
}
local result={cases={}}
local function write() jsonWriteFile('/settings/hotw_pose_validation.json',result,true) end
local function nextStage(n) stage=n; at=time; result.stage=n; result.case=index; write() end
local function array(v) return {v.x,v.y,v.z} end
local function axes(q) return {array(q*vec3(1,0,0)),array(q*vec3(0,1,0)),array(q*vec3(0,0,1))} end
local function capture(label)
  local v=be:getPlayerVehicle(0)
  local data=core_vehicle_manager.getVehicleData(v:getID()).vdata
  local frame=assert(require('hotw/animatedActor').getFrame(),'No actor frame')
  local sample={actor=require('hotw/animatedActor').diagnostics(),frame=axes(frame.rotation),
    up=array(v:getDirectionVectorUp()),forward=array(v:getDirectionVector()),settings=extensions.hotw.getWheelSettings()}
  for _,p in pairs(data.props) do
    if p.func=='steering' or p.mesh=='hotw_arms_prop' then
      local m=v:getProp(p.pid):getLiveTransformWorld()
      sample[p.func=='steering' and 'wheel' or 'binding']={axes=axes(quat(m:toQuatF())),origin=array(m:getColumn(3)),axis=array(vec3(p.rotation)),base=p.baseRotation}
    end
  end
  local path='/settings/hotw_pose_'..cases[index].name..'_'..label
  screenshot.doScreenshot(nil,nil,path,'png'); sample.screenshot=path..'.png'
  result.cases[index][label]=sample; write()
end
local function steer(degrees)
  local v=be:getPlayerVehicle(0)
  local data=core_vehicle_manager.getVehicleData(v:getID()).vdata
  v:queueLuaCommand("input.event('steering',"..tostring(degrees/steeringLock)..",1)")
end
local function correctAngle(degrees)
  local actual=math.abs(require('hotw/animatedActor').getFrame().steeringAngle)
  if math.abs(actual-math.abs(degrees))<=.25 then return false end
  assert(actual>1,'Steering did not advance')
  steeringLock=steeringLock*actual/math.abs(degrees); steer(degrees); at=time; return true
end
local function run()
  if stage==0 and time>6 then
    freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json'); nextStage(1)
  elseif stage==1 and time-at>12 and be:getPlayerVehicle(0) then
    local c=cases[index]; local config=jsonDecode(assert(readFile('/'..c.config),'Missing config '..c.config))
    if not config.parts then config={parts=config} end
    if c.part then
      if config.parts then config.parts[c.slot]=c.part else config[c.slot]=c.part end
    end
    core_vehicles.replaceVehicle(c.car,{config=config}); result.cases[index]={name=c.name}; nextStage(2)
  elseif stage==2 and time-at>13 then
    core_camera.setByName(0,'driver',false)
    steeringLock=720
    simTimeAuthority.pause(false); steer(0); nextStage(3)
  elseif stage==3 and time-at>4 then
    if cases[index].part then assert(extensions.hotw.getWheelSettings().key=='steer_01a','Shared wheel was not equipped') end
    capture('neutral'); steer(90); nextStage(4)
  elseif stage==4 and time-at>4 then
    if correctAngle(90) then return end
    capture('positive'); steer(-90); nextStage(5)
  elseif stage==5 and time-at>4 then
    if correctAngle(-90) then return end
    capture('negative'); steer(0)
    if index<#cases then index=index+1; nextStage(1)
    else result.finished=true; result.success=true; write() end
  end
end
function M.update(dt)
  if result.finished then return end
  time=time+(dt or 0)
  local ok,err=pcall(run)
  if not ok then result.error=tostring(err); result.finished=true; write() end
end
return M
