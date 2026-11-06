-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={dependencies={'hotw'}}
local p=require('hotw/passengers');local actors=require('hotw/passengerActors')
local result={success=false,cases={},switches={},api=Engine.Render.getAdapterType()}
local stage,time,at,first,second,switches=0,0,0,nil,nil,0
local recording,window=false,nil;local frameClock=hptimer();local metrics={};local graph=false
local lastInput,turnClock=0,0;local paused
local function stats(values)
 table.sort(values);local sum=0;for _,n in ipairs(values)do sum=sum+n end
 return #values>0 and{mean=sum/#values,p95=values[math.ceil(#values*.95)],max=values[#values],samples=#values}or{}
end
local function advance(n)stage=n;at=time end
local function control(throttle,brake,steering)
 local v=be:getPlayerVehicle(0)
 if v then v:queueLuaCommand(string.format("input.event('throttle',%.6f,1);input.event('brake',%.6f,1);input.event('steering',%.6f,1)",throttle,brake,steering))end
end
local function finish(err)
 recording=false;control(0,1,0);simTimeAuthority.pause(false)
 if graph then togglePerformanceGraph();graph=false end
 result.success=not err;result.error=err and tostring(err);result.finished=true
 jsonWriteFile('/settings/hotw_tab_navigation_result.json',result,true)
end
local function check()
 local v=be:getPlayerVehicle(0);local id=v:getID();local d=p.diagnostics();local count=0;local occupied={}
 for _,seat in ipairs(d.seats)do if seat.visible then
  count=count+1;occupied[seat.seat]=true;assert(seat.vehicle==id,'Passengers remained in inactive vehicle')
  assert(seat.physics.source=='inertia','Native Bob physics reactivated')
  assert(seat.baseLegError==0,'Passenger leg rest pose changed')
 end end
 assert(count==2,'Expected two rear passengers on current vehicle')
 assert(d.actors<=4,'Repeated switching leaked passenger actors')
 for _,s in ipairs(gameplay_seatOccupants.getSeats(id))do if not s.isDriver then assert(not s.occupied,'Native occupants created while official display is disabled') end end
 for a in pairs(actors.maskActors())do if a.visible then
  local transform=a.object:getTransform()
  assert((transform:getColumn(3)-a.position):length()<.001,'Native passenger lost seat position')
  for i=0,2 do local axis=vec3(i==0 and 1 or 0,i==1 and 1 or 0,i==2 and 1 or 0)
   assert((transform:getColumn(i)-a.rotation*axis):length()<.0001,'Native passenger lost seat rotation')
  end
 end end
 assert(require('hotw/fullBodyRenderer').isDrawing(),'Driver disappeared during driving or switching')
 return d
end
local function startWindow(name,driving)
 local v=be:getPlayerVehicle(0)
 local expected=name:find('_free',1,true)and'free'or'orbit';assert(core_camera.getActiveCamName(0)==expected,'Unexpected active camera')
 window={name=name,camera=core_camera.getActiveCamName(0),globalCamera=core_camera.getActiveGlobalCameraName(0),model=v:getJBeamFilename(),frames={},LuaPre={},LuaGC={},Render={},maxSpeed=0,
  yawRateMin=0,yawRateMax=0,steeringMin=0,steeringMax=0,startPosition=v:getPosition():toTable(),driving=driving}
 lastInput=-1;turnClock=time;frameClock:stopAndReset();recording=true
 if driving then v:queueLuaCommand("electrics.setIgnitionLevel(2);input.event('parkingbrake',0,1);controller.mainController.setState({grb_bhv='arcade',grb_mde='D'})")end
end
local function endWindow()
 recording=false;local v=be:getPlayerVehicle(0)
 window.distance=(v:getPosition()-vec3(window.startPosition)):length();window.passengers=check()
 for _,name in ipairs({'frames','LuaPre','LuaGC','Render'})do window[name]=stats(window[name])end
 window.fps=1000/window.frames.mean
 if window.driving then
  assert(window.maxSpeed>2 and window.distance>4,'Driving test did not move the vehicle')
  assert(window.steeringMin<-.4 and window.steeringMax>.4,'Both steering directions were not exercised')
  assert(window.yawRateMin<-.01 and window.yawRateMax>.01,'Vehicle did not turn in both directions')
 end
 window.previousForward=nil;result.cases[#result.cases+1]=window
 jsonWriteFile('/settings/hotw_rear_driving_partial.json',result,true)
end
local function switchVehicle()
 control(0,1,0);local old=be:getPlayerVehicle(0):getID();local timer=hptimer()
 extensions.core_input_vehicleSwitching.switchCycleVehicle(0,1)
 local elapsed=timer:stop();local id=be:getPlayerVehicle(0):getID()
 assert(id~=old and(id==first or id==second),'The Tab action did not switch between test vehicles')
 switches=switches+1;result.switches[#result.switches+1]={from=old,to=id,commandMs=elapsed,frames={},LuaPre={}}
 commands.setGameCamera();core_camera.setByName(0,'orbit',false);advance(8)
end
function M.onPreRender(dtReal)
 local elapsed=frameClock:stopAndReset()
 if stage==8 then
  local transition=result.switches[#result.switches];transition.frames[#transition.frames+1]=elapsed
  table.clear(metrics);Engine.Debug.getLastPerformanceMetrics(metrics)
  if type(metrics.LuaPre)=='number'then transition.LuaPre[#transition.LuaPre+1]=metrics.LuaPre end
 end
 if not recording then return end
 window.frames[#window.frames+1]=elapsed;table.clear(metrics);Engine.Debug.getLastPerformanceMetrics(metrics)
 for _,name in ipairs({'LuaPre','LuaGC','Render'})do if type(metrics[name])=='number'then window[name][#window[name]+1]=metrics[name]end end
 local v=be:getPlayerVehicle(0);window.maxSpeed=math.max(window.maxSpeed,v:getVelocity():length())
 local f=v:getDirectionVector()
 if window.previousForward and dtReal and dtReal>0 then
  local old=window.previousForward;local rate=math.atan2(old:cross(f):dot(v:getDirectionVectorUp()),old:dot(f))/dtReal
  window.yawRateMin=math.min(window.yawRateMin,rate);window.yawRateMax=math.max(window.yawRateMax,rate)
 end
 window.previousForward=f
end
function M.onUpdate(dt)
 if result.finished then return end;time=time+(dt or 0)
 local ok,err=pcall(function()
  if recording and window.driving and time-lastInput>.1 then
   local steering=.65*math.sin((time-turnClock)*math.pi/2)
   control(.55,0,steering);window.steeringMin=math.min(window.steeringMin,steering);window.steeringMax=math.max(window.steeringMax,steering);lastInput=time
  end
  if stage==0 and time>4 then
   settings.setValue('vsync',false);settings.setValue('fpsLimitEnabled',false);settings.setValue('fpsLimitBackgroundEnabled',false)
   freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json',nil,nil,false);advance(1)
  elseif stage==1 and time-at>10 then core_vehicles.replaceVehicle('legran',{});advance(2)
  elseif stage==2 and time-at>8 then
   first=be:getPlayerVehicle(0):getID();local ui=require('hotw/uiSettings').state()
   ui.general.enabled=true;ui.general.motionBlurMask=true;ui.visibility.head=true;ui.visibility.officialDriver=false
   for _,key in ipairs({'head','upperBody','lowerBody','hands','arms'})do ui.visibility[key]=true;assert(p.setOptionLink('visibility',key,true).success)end
   for _,key in ipairs({'headPhysics','headMovement'})do assert(p.setOptionLink('animation',key,true).success)end
   ui.animation.headPhysics=true;ui.animation.headMovement=true;assert(require('hotw/uiSettings').apply(ui).success)
   assert(require('hotw/characters').select('default').success)
   for _,s in ipairs(p.state().seats)do if not s.driver then assert(p.setSeat(s.id,false).success)end end
   for _,s in ipairs(p.state().seats)do if not s.driver and s.row>1 then
    local wanted=s.column==1 and'robocop'or'dummy_robot'
    for _,c in ipairs(require('hotw/characters').state().characters)do assert(p.setAllowed(c.id,c.id==wanted).success)end
    assert(p.setSeat(s.id,true).success)
   end end
   commands.setGameCamera();core_camera.setByName(0,'orbit',false);advance(3)
  elseif stage==3 and time-at>2 then startWindow('legran_parked',false);advance(4)
  elseif stage==4 and time-at>4 then endWindow();startWindow('legran_slalom',true);advance(5)
  elseif stage==5 and time-at>10 then
   endWindow();control(0,1,0)
   core_vehicles.spawnNewVehicle('autobello',{autoEnterVehicle=true,pos=be:getPlayerVehicle(0):getPosition()+vec3(12,0,.5)})
   advance(6)
  elseif stage==6 and time-at>9 then
   second=be:getPlayerVehicle(0):getID();assert(second~=first and be:getPlayerVehicle(0):getJBeamFilename()=='autobello','Second vehicle did not spawn')
   commands.setGameCamera();core_camera.setByName(0,'orbit',false);check();startWindow('autobello_slalom',true);advance(7)
  elseif stage==7 and time-at>10 then endWindow();control(0,1,0);switchVehicle()
  elseif stage==8 and time-at>.5 then
   local transition=result.switches[#result.switches];transition.frames=stats(transition.frames);transition.LuaPre=stats(transition.LuaPre);transition.passengers=check();startWindow('tab_'..switches,false);advance(9)
  elseif stage==9 and time-at>2 then
   endWindow()
   if switches<12 then switchVehicle()
   else commands.setFreeCamera();advance(10)end
  elseif stage==10 and time-at>2 then startWindow('after_switches_free',false);advance(11)
  elseif stage==11 and time-at>4 then endWindow();commands.setGameCamera();core_camera.setByName(0,'orbit',false);advance(12)
  elseif stage==12 and time-at>2 then startWindow('after_switches_orbit',false);advance(13)
  elseif stage==13 and time-at>5 then
   endWindow();paused={};simTimeAuthority.pause(true);advance(14)
  elseif stage==14 and time-at>.4 then
   for a in pairs(actors.maskActors())do if a.visible then paused[a]=a.animation.diagnostics().phase end end
   advance(15)
  elseif stage==15 and time-at>.6 then
   for a,phase in pairs(paused)do assert(a.animation.diagnostics().phase==phase,'Passenger idle advanced while paused')end
   simTimeAuthority.pause(false);togglePerformanceGraph();graph=true;advance(16)
  elseif stage==16 and time-at>7 then
   jsonWriteFile('/settings/hotw_rear_graph_ready.json',{ready=true,vehicle=be:getPlayerVehicle(0):getID()},true);screenshot.doScreenshot(nil,nil,'/settings/hotw_ui_grip_driving_graph','png');advance(17)
  elseif stage==17 and time-at>1 then result.final=check();finish()
  end
  assert(time<260,'Driving and switching profile timed out')
 end)
 if not ok then finish(err)end
end
return M
