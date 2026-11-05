-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
local passengers=require('hotw/passengers')
local renderer=require('hotw/fullBodyRenderer')
local result={success=false,finished=false,press={},release={},vehicles={}}
local stage,time,at=0,0,0
local first,second,third,baseline
local function nextStage(n)stage=n;at=time end
local function finish(err)
 result.success=not err;result.finished=true;result.error=err and tostring(err)
 jsonWriteFile('/settings/hotw_tab_navigation_result.json',result,true);stage=99
end
local function checkFocus(id)
 local diag=passengers.diagnostics();local visible=0
 for _,actor in ipairs(diag.seats)do if actor.visible then
  assert(actor.vehicle==id,'HOTW passenger remains visible in previous vehicle');visible=visible+1
 end end
 assert(visible==2,'New vehicle did not inherit two global passengers: '..visible)
 result.vehicles[#result.vehicles+1]={id=id,visible=visible,actors=diag.actors,models=diag.models}
 return diag
end
local function sample(out)
 local d=renderer.diagnostics();local foot=assert(d.feet and d.feet.L,'Left foot missing')
 assert(not foot.resting and d.pedals.clutch,'Manual clutch binding missing')
 assert((vec3(foot.contact)-vec3(foot.target)):length()<.002,'Rig foot lost smoothed contact')
 out[#out+1]={time=time-at,point=deepcopy(foot.contact),value=d.pedals.clutch.value}
end
local function continuous(samples)
 assert(#samples>3,'Not enough clutch samples')
 local start,goal=vec3(samples[1].point),vec3(samples[#samples].point)
 local total=(goal-start):length();assert(total>.002,'Clutch pedal did not move enough')
 local intermediate=false;local maxStep=0
 for i=2,#samples do
  local p=vec3(samples[i].point)
  maxStep=math.max(maxStep,(p-vec3(samples[i-1].point)):length())
  if (p-start):length()>.0005 and (p-goal):length()>.0005 then intermediate=true end
 end
 assert(intermediate,'Clutch jumped directly between endpoints')
 return {distance=total,maxStep=maxStep,samples=#samples}
end
function M.onUpdate(dt)
 time=time+(dt or 0)
 local ok,err=pcall(function()
  local v=be:getPlayerVehicle(0)
  if stage==0 and time>4 then
   settings.setValue('autoClutch',false);settings.setValue('defaultGearboxBehavior','realistic')
   freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json',nil,nil,false);nextStage(1)
  elseif stage==1 and time-at>10 and scenetree.MissionGroup then
   core_vehicles.spawnNewVehicle('etk800',{autoEnterVehicle=true,pos=vec3(0,0,.6)});nextStage(2)
  elseif stage==2 and time-at>9 and v then
   local ui=require('hotw/uiSettings');local values=ui.state();values.general.enabled=true;values.animation.pedals=true;values.visibility.officialDriver=false
   assert(ui.apply(values).success);passengers.clear();first=v:getID()
   baseline={};for _,s in ipairs(gameplay_seatOccupants.getSeats(first))do baseline[s.seatId]=s.occupied end
   for _,c in ipairs(require('hotw/characters').state().characters)do assert(passengers.setAllowed(c.id,c.id=='default').success)end
   for _,s in ipairs(passengers.state().seats)do if not s.driver then assert(passengers.setSeat(s.id,s.id=='FR'or s.id=='RL').success)end end
   nextStage(3)
  elseif stage==3 and time-at>1 then
   checkFocus(first)
   core_vehicles.spawnNewVehicle('covet',{autoEnterVehicle=true,config='/vehicles/covet/DX_M.pc',pos=vec3(4,0,.6)});nextStage(4)
  elseif stage==4 and time-at>9 and v and v:getID()~=first then
   second=v:getID();checkFocus(second)
   result.nativeAfterLeave=deepcopy(gameplay_seatOccupants.getSeats(first));result.nativeBefore=deepcopy(baseline)
   for _,s in ipairs(result.nativeAfterLeave)do if not s.isDriver then assert(s.occupied==baseline[s.seatId],'Leaving car left an owned native passenger or removed an existing one: '..s.seatId)end end
   v:queueLuaCommand('controller.mainController.setGearboxMode("realistic");input.event("clutch",0,1);input.event("throttle",0,1);input.event("brake",0,1)')
   simTimeAuthority.pause(false);nextStage(5)
  elseif stage==5 and time-at>1 then
   result.before=deepcopy(renderer.diagnostics().feet.L);sample(result.press)
   v:queueLuaCommand('input.event("clutch",1,1)');nextStage(6)
  elseif stage==6 then
   sample(result.press)
   if time-at>.45 then sample(result.release);v:queueLuaCommand('input.event("clutch",0,1)');nextStage(7)end
  elseif stage==7 then
   sample(result.release)
   if time-at>.45 then
    result.pressMotion=continuous(result.press);result.releaseMotion=continuous(result.release)
    core_vehicles.spawnNewVehicle('etk800',{autoEnterVehicle=true,pos=vec3(8,0,.6)});nextStage(8)
   end
  elseif stage==8 and time-at>9 and v and v:getID()~=second then
   third=v:getID();checkFocus(third)
   be:enterVehicle(0,be:getObjectByID(first));nextStage(9)
  elseif stage==9 and time-at>3 then
   assert(be:getPlayerVehicle(0):getID()==first,'Return vehicle switch failed');checkFocus(first)
   local saved=jsonReadFile('/settings/hotw/passengers.json')
   assert(saved.seats and saved.vehicles==nil,'Passenger preferences are still saved by vehicle')
   result.selection=deepcopy(saved.seats);finish()
  end
  if time>150 and not result.finished then error('Focus/clutch test timed out')end
 end)
 if not ok then finish(err)end
end
return M
