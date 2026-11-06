-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={dependencies={'hotw'}}
local p=require('hotw/passengers');local result={success=false,cases={}}
local stage,time,at,index=0,0,0,1;local modes={'disabled','driver','passengers'}
local proof=false;local file;local proofCamera,proofRotation
local window;local clock=hptimer();local metrics={}
local function advance(n)stage=n;at=time end
local function stats(a)
 table.sort(a);local total=0;for _,v in ipairs(a)do total=total+v end
 return{mean=total/#a,p50=a[math.ceil(#a*.5)],p95=a[math.ceil(#a*.95)],samples=#a}
end
local function configure()
 local mode=modes[index];local ui=require('hotw/uiSettings').state();ui.general.enabled=mode~='disabled';ui.general.motionBlurMask=true;ui.visibility.officialDriver=false;ui.visibility.head=true
 ui.animation.headPhysics=true;ui.animation.headMovement=false
 assert(require('hotw/uiSettings').apply(ui).success)
 for _,s in ipairs(p.state().seats)do if not s.driver then assert(p.setSeat(s.id,mode=='passengers').success)end end
 advance(3)
end
local function finish(err)
 result.success=not err;result.error=err and tostring(err);result.finished=true
 if file then core_replay.stopAndUnload();FS:removeFile(file);file=nil end
 jsonWriteFile('/settings/hotw_tab_navigation_result.json',result,true)
end
function M.onPreRender()
 if proofCamera then core_camera.setPosition(0,proofCamera);core_camera.setRotation(0,proofRotation)end
 local elapsed=clock:stopAndReset();if not window then return end
 window.frames[#window.frames+1]=elapsed;table.clear(metrics);Engine.Debug.getLastPerformanceMetrics(metrics)
 for _,key in ipairs({'LuaPre','LuaGC','Physics','Render'})do if type(metrics[key])=='number'then window[key][#window[key]+1]=metrics[key]end end
end
function M.onUpdate(dt)
 if result.finished then return end;time=time+(dt or 0)
 local ok,err=pcall(function()
  if stage==0 and time>4 then
   settings.setValue('vsync',false);settings.setValue('fpsLimitEnabled',false);settings.setValue('fpsLimitBackgroundEnabled',false)
   freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json',nil,nil,false);advance(1)
  elseif stage==1 and time-at>10 then core_vehicles.replaceVehicle('etk800',{});advance(2)
  elseif stage==2 and time-at>9 then
   assert(require('hotw/characters').select('ada').success)
   for _,s in ipairs(p.state().seats)do if not s.driver then assert(p.setSeat(s.id,false).success)end end
   for _,c in ipairs(require('hotw/characters').state().characters)do assert(p.setAllowed(c.id,c.id=='ada').success)end
   commands.setGameCamera();core_camera.setByName(0,'orbit',false);configure()
  elseif stage==3 and time-at>3 then window={name=modes[index],frames={},LuaPre={},LuaGC={},Physics={},Render={}};clock:stopAndReset();advance(4)
  elseif stage==4 and time-at>8 then
   local row=window;window=nil
   for _,key in ipairs({'frames','LuaPre','LuaGC','Physics','Render'})do if #row[key]>0 then row[key]=stats(row[key])else row[key]=nil end end
   row.fps=1000/row.frames.mean;row.native=gameplay_seatOccupants.getSeats(be:getPlayerVehicle(0):getID());row.passengers=p.diagnostics().visible
   result.cases[#result.cases+1]=row;index=index+1
   if modes[index]then configure()elseif proof then
    local ui=require('hotw/uiSettings').state();ui.visibility.officialDriver=true;assert(require('hotw/uiSettings').apply(ui).success)
    local recording=core_replay.startRecording();assert(recording.success,recording.message);file=recording.filename;advance(5)
   else finish()end
  elseif stage==5 and time-at>3 then
   local ui=require('hotw/uiSettings').state();ui.visibility.officialDriver=false;assert(require('hotw/uiSettings').apply(ui).success)
   assert(core_replay.stopRecording({autoplayAfterStopping=true}).success);advance(6)
  elseif stage==6 and core_replay.getState()=='playback'and time-at>5 then
   core_replay.pause(true);core_replay.seek(.3);advance(7)
  elseif stage==7 and time-at>1 then
   for actor in pairs(require('hotw/passengerActors').maskActors())do if actor.visible then
    local head=actor.out[actor.spec.names['DRIVER:RIG_Head']]
    local target=actor.position+actor.rotation*vec3(head[4],head[8],head[12])
    local forward=actor.rotation*vec3(0,-1,0);local up=be:getPlayerVehicle(0):getDirectionVectorUp()
    proofCamera=target+forward*.8+up*.05;proofRotation=quatFromDir(target-proofCamera,up);commands.setFreeCamera();break
   end end
   assert(proofCamera,'No HOTW passenger for replay proof');advance(8)
  elseif stage==8 and time-at>2 then
   result.proof={native=gameplay_seatOccupants.getSeats(be:getPlayerVehicle(0):getID()),passengers=p.diagnostics().visible}
   for _,seat in ipairs(result.proof.native)do assert(not seat.occupied,'Replay proof has native occupied seat')end
   screenshot.doScreenshot(nil,nil,'/settings/hotw_ui_grip_native_seat_proof','png');advance(9)
  elseif stage==9 and time-at>1 then proofCamera=nil;finish()
  end
  assert(time<120,'Native seat profile timed out')
 end)
 if not ok then finish(err)end
end
return M
