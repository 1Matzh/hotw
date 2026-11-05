-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={dependencies={'hotw'}}
local elapsed,stage,at,index=0,0,0,1
local cases={{'etk800','856_ttsport_DCT'},{'scintilla'},{'etk800','856_ttsport_DCT'}}
local report={success=false,cases={}}
local live
function M.onExtensionLoaded()
 local request=jsonReadFile('/hotw/testing/paddle-validation.json')or{}
 if request.quick then cases={cases[1],cases[2],cases[3]}end
end
local function cleanupCheck()
 local folders={'/temp/hotw/paddle-meshes/','/temp/temp/hotw/paddle-meshes/'}
 local probe='hotw_cleanup_validation.keep'
 local files={}
 for _,folder in ipairs(folders)do
  FS:directoryCreate(folder,true);assert(writeFile(folder..probe,'HOTW cleanup validation')~=false)
  for _,path in ipairs(FS:findFiles(folder,'*',0,false,false)or{})do
   if path:find('/hotw_paddle_',1,true)then files[#files+1]=path end
  end
 end
 assert(#files>=4,'Expected generated paddle source and mirrored binaries')
 extensions.hotw.onClientEndMission()
 for _,path in ipairs(files)do assert(not FS:fileExists(path),'Owned paddle cache survived mission end: '..path)end
 for _,folder in ipairs(folders)do assert(readFile(folder..probe)=='HOTW cleanup validation','Unrecognized file removed')end
 local module=require('hotw/paddleMeshes');local data={props={[0]={mesh='etk800_paddles',func='steering'}}}
 assert(module.prepare(data),'Paddle cache did not rebuild after cleanup')
 assert(FS:fileExists(module.directory()..'hotw_paddle_etk800_paddles.dae'),'Regenerated source missing')
 for _,folder in ipairs(folders)do FS:removeFile(folder..probe)end
 module.clear()
 report.cleanup={removed=#files,unknownFilesPreserved=true,regenerated=true}
end
local function finish(err)
 if not err then local ok,message=pcall(cleanupCheck);if not ok then err=tostring(message)end end
 report.error=err;report.success=not err
 jsonWriteFile('/settings/hotw_tab_navigation_result.json',report,true);stage=99
end
local function nextStage(n)stage=n;at=elapsed end
function M.onUpdate(dt)
 elapsed=elapsed+dt
 if stage==99 then return end
 local ok,err=pcall(function()
  if stage==0 and elapsed>4 then freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json');nextStage(1)
  elseif stage==1 and elapsed-at>15 and be:getPlayerVehicle(0)then
   core_vehicles.replaceVehicle(cases[index][1],{config=cases[index][2]});nextStage(2)
  elseif stage==2 and elapsed-at>8 then
   local vehicle=assert(be:getPlayerVehicle(0));local data=assert(core_vehicle_manager.getVehicleData(vehicle:getID())).vdata
   local found={};local anchor,axis
   for _,p in pairs(data.props or{})do
    if p.hotwPaddleSide then
     assert(vehicle:getProp(p.pid),'Split native paddle absent');found[p.hotwPaddleSide]=p
    elseif(p.originalMesh or p.mesh)=='hotw_arms_prop'and not p.hotwReplaySignal then anchor=vehicle:getProp(p.pid);axis=p.hotwSteeringAxis end
   end
   assert(found.L and found.R,'Independent paddles absent: '..cases[index][1])
   local motion=require('hotw/paddleProps');motion.reset()
   local left,right=vehicle:getProp(found.L.pid),vehicle:getProp(found.R.pid)
   local l0,r0=vec3(left:getBaseTranslationGlobal()),vec3(right:getBaseTranslationGlobal())
   motion.update(vehicle,data,{L={},R={clip='up',time=.12,duration=.24}},anchor,axis)
   local delta=right:getBaseTranslationGlobal()-r0
   assert(math.abs(delta:length()-.006)<.00001,'Native travel is not 6 mm')
   assert((left:getBaseTranslationGlobal()-l0):length()<.00001,'Inactive native paddle moved')
   motion.reset();assert((right:getBaseTranslationGlobal()-r0):length()<.00001,'Native release failed')
   assert(require('hotw/fullBodyRenderer').isDrawing(),'Driver renderer unavailable')
   live={vehicle=vehicle,L=left,R=right,l0=l0,r0=r0,peakL=0,peakR=0,
    result={model=cases[index][1],config=cases[index][2],left=left:getMeshName(),right=right:getMeshName(),travel=delta:length()}}
   require('hotw/shiftAnimation').event(vehicle:getID(),'paddle',1);nextStage(3)
  elseif stage==3 or stage==4 then
   live.peakL=math.max(live.peakL,(live.L:getBaseTranslationGlobal()-live.l0):length())
   live.peakR=math.max(live.peakR,(live.R:getBaseTranslationGlobal()-live.r0):length())
   if elapsed-at>.6 then
    local dl,dr=(live.L:getBaseTranslationGlobal()-live.l0):length(),(live.R:getBaseTranslationGlobal()-live.r0):length()
    assert(dl<.00001 and dr<.00001,'Renderer did not release paddles')
    if stage==3 then
     assert(live.peakR>.0045 and live.peakL<.00001,'Rendered right-hand gesture did not animate only its paddle')
     live.result.renderedRight=live.peakR;live.peakR=0
     require('hotw/shiftAnimation').event(live.vehicle:getID(),'paddle',-1);nextStage(4)
    else
     assert(live.peakL>.0045 and live.peakR<.00001,'Rendered left-hand gesture did not animate only its paddle')
     live.result.renderedLeft=live.peakL;report.cases[#report.cases+1]=live.result
     index=index+1
     if cases[index]then core_vehicles.replaceVehicle(cases[index][1],{config=cases[index][2]});nextStage(2)else finish()end
    end
   end
  end
 end)
 if not ok then finish(tostring(err))end
 if elapsed>170 and stage~=99 then finish('Native probe timeout')end
end
return M
