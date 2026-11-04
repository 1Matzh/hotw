-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={dependencies={'hotw'}}
local elapsed,at,stage,index=0,0,0,1
local label='baseline'
local report={finished=false,performance={},vehicles={}}
local recording,samples,heaps,costs,allocations=false,{},{},{},{}
local timer=hptimer();local perf={}
local currentCase,initialPosition,missing,session
local modes={'before_edit','after_cancel','after_save','disabled'}
local cases={{'jagftype15kene','S M'},{'jagftype15kene','S'},{'G20_Domestic','330i RWD'},
 {'gtishka','43'},{'acma45ken','stock_amg_LHD'}}
local function checkpoint()
 jsonWriteFile('/settings/hotw_stutter_result.json',report,true)
end
local function nextStage(n)stage=n;at=elapsed end
local function stats(v)
 if #v==0 then return{}end
 table.sort(v);local sum=0;for _,n in ipairs(v)do sum=sum+n end
 return{n=#v,mean=sum/#v,p95=v[math.ceil(#v*.95)],p99=v[math.ceil(#v*.99)],max=v[#v]}
end
local function observe(module,name,key)
 local original=module[name];local clock=hptimer()
 module[name]=function(...)
  if not recording then return original(...)end
  local before=collectgarbage('count');clock:stopAndReset()
  local a,b,c=original(...)
  costs[key][#costs[key]+1]=clock:stop()
  local delta=collectgarbage('count')-before
  if delta>0 then allocations[key]=allocations[key]+delta end
  return a,b,c
 end
end
function M.onExtensionLoaded()
 local request=jsonReadFile('/hotw/testing/stutter-request.json')or{}
 label=request.label or label;report.label=label
 observe(require('hotw/clipIK'),'liveEditorPose','calibratedPose')
 observe(require('hotw/fullBodyRig'),'pose','bodyPose')
 observe(extensions.hotw,'onPreRender','render')
end
local function inspectShape(model)
 if report.shapes and report.shapes[model]then return end
 report.shapes=report.shapes or{}
 local paths=FS:findFiles('/vehicles/'..model..'/','*.dae',0,false,false)or{}
 if #paths==0 then return end
 local path=paths[1];for _,p in ipairs(paths)do if p=='/vehicles/'..model..'/'..model..'.dae'then path=p;break end end
 local folder='/temp/hotw/vehicle-inspection/';FS:directoryCreate(folder,true)
 local stem=folder..model;local input=stem..'_source.cdae'
 local file=assert(io.open(input,'wb'));assert(file:write(assert(readFile(path))));file:close()
 local code='datablock StaticShapeData(hotwVehicleInspectData) {shapeFile="'..input..'";collisionType="None";}; new StaticShape(hotwVehicleInspectLoader) {dataBlock=hotwVehicleInspectData;position="0 0 -10000";}; singleton TSShapeConstructor(hotwVehicleInspectShape) {baseShape="'..input..'";}; '
 code=code..'hotwVehicleInspectShape.setFieldValue("objectCount",hotwVehicleInspectShape.getObjectCount(),0); for(%i=0;%i<hotwVehicleInspectShape.getObjectCount();%i++){hotwVehicleInspectShape.setFieldValue("object" @ %i,hotwVehicleInspectShape.getObjectName(%i),0);} hotwVehicleInspectShape.saveShape("'..stem..'.cdae");'
 assert(writeFile(stem..'_inspect.cs',code)~=false);TorqueScriptLua.exec(stem..'_inspect.cs')
 local shape=scenetree.findObject('hotwVehicleInspectShape');local names={}
 if shape then for i=0,(tonumber(shape:getField('objectCount',0))or 0)-1 do names[#names+1]=shape:getField('object'..i,0)end end
 report.shapes[model]={path=path,names=names}
 for _,name in ipairs({'hotwVehicleInspectShape','hotwVehicleInspectLoader','hotwVehicleInspectData'})do local object=scenetree.findObject(name);if object then object:delete()end end
end
local function beginMode()
 recording=false
 if modes[index]=='after_cancel'or modes[index]=='after_save'then
  local settings=require('hotw/wheelSettings');session=settings.openEditor('hands')
  assert(session.session,'Hand editor did not open')
  local value=deepcopy(session.values);value.R.position[1]=value.R.position[1]+.005
  assert(settings.previewEditor(session.session,value,'R','position').success~=false)
  assert(settings.closeEditor(session.session,modes[index]=='after_save').success~=false)
 elseif modes[index]=='disabled'then extensions.hotw.setEnabled(false)end
 nextStage(3)
end
function M.onPreRender()
 local wall=timer:stopAndReset()
 if label=='contacts'and(stage==6 or stage==7)then
  local vehicle=be:getPlayerVehicle(0);local point=vehicle and require('hotw/shifterTarget').position(vehicle)
  if point then debugDrawer:drawSphere(point,.012,ColorF(1,.2,0,1))end
 end
 if not recording then return end
 samples[#samples+1]=wall
 if Engine.Debug and Engine.Debug.getLastPerformanceMetrics then
  table.clear(perf);Engine.Debug.getLastPerformanceMetrics(perf)
  for _,key in ipairs({'LuaGC','LuaPre','Lua'})do
   local v=perf[key];if type(v)=='number'then heaps[key][#heaps[key]+1]=v end
  end
 end
 if #samples%12==0 then heaps.memory[#heaps.memory+1]={t=elapsed-at,kib=collectgarbage('count')}end
end
local function nextVehicle()
 index=index+1
 if cases[index]then core_vehicles.replaceVehicle(cases[index][1],{config='vehicles/'..cases[index][1]..'/'..cases[index][2]..'.pc'});nextStage(6)
 else report.finished=true;checkpoint();nextStage(99)end
end
function M.onUpdate(dt)
 elapsed=elapsed+dt
 if stage==99 then return end
 local ok,err=pcall(function()
  local vehicle=be:getPlayerVehicle(0)
  if stage==0 and elapsed>4 then freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json');nextStage(1)
  elseif stage==1 and elapsed-at>14 and vehicle then
   if label=='contacts'then
    core_vehicles.replaceVehicle(cases[1][1],{config='vehicles/'..cases[1][1]..'/'..cases[1][2]..'.pc'});nextStage(6)
   else core_vehicles.replaceVehicle('scintilla',{});nextStage(2)end
  elseif stage==2 and elapsed-at>8 then
   settings.setValue('fpsLimitBackgroundEnabled',false)
   local prefs=require('hotw/uiSettings').state();prefs.general.enabled=true;prefs.debug.enabled=false
   prefs.animation.shifting=true;require('hotw/uiSettings').apply(prefs)
   vehicle:queueLuaCommand("controller.setFreeze(1);electrics.setIgnitionLevel(0);input.event('parkingbrake',1,1)")
   beginMode()
  elseif stage==3 and elapsed-at>2 then
   samples={};heaps={LuaGC={},LuaPre={},Lua={},memory={}}
   costs={render={},bodyPose={},calibratedPose={}};allocations={render=0,bodyPose=0,calibratedPose=0}
   recording=true;nextStage(4);timer:stopAndReset()
  elseif stage==4 then
   if math.floor((elapsed-at)*10)~=math.floor((elapsed-at-dt)*10)then
    vehicle:queueLuaCommand(string.format("input.event('steering',%.6f,1)",math.sin((elapsed-at)*1.1)*.55))
   end
   if elapsed-at>12 then
    recording=false;local item={frames=stats(samples),costs={},allocations={},phases={},memory=heaps.memory}
    for k,v in pairs(costs)do item.costs[k]=stats(v);item.allocations[k]=allocations[k]/math.max(1,#v)end
    for _,k in ipairs({'LuaGC','LuaPre','Lua'})do item.phases[k]=stats(heaps[k])end
    report.performance[modes[index]]=item;checkpoint();index=index+1
    if modes[index]then beginMode()else
     extensions.hotw.setEnabled(true);index=1
     core_vehicles.replaceVehicle(cases[index][1],{config='vehicles/'..cases[index][1]..'/'..cases[index][2]..'.pc'});nextStage(6)
    end
   end
  elseif stage==6 and elapsed-at>9 then
   local data=core_vehicle_manager.getVehicleData(vehicle:getID()).vdata
   if label=='after'then
    local ok,error=pcall(inspectShape,cases[index][1]);if not ok then report.inspectionError=tostring(error)end
   end
   if label~='before'then
    local p=require('hotw/wheelSelector').select(data.props,true)
    if p then
     local center=vehicle:getProp(p.pid):getLiveTransformWorld():getColumn(3)+vehicle:getPosition()
     local forward,up=vehicle:getDirectionVector(),vehicle:getDirectionVectorUp();local right=forward:cross(up)
     local camera=center-forward*.4+right*.5+up*.3;local target=center+right*.2-up*.18
     if label=='contacts'then camera=center-forward*.45+right*.4+up*.12;target=require('hotw/shifterTarget').position(vehicle)or target end
     core_camera.setByName(0,'free',false);core_camera.setPosition(0,camera);core_camera.setRotation(vehicle:getID(),quatFromDir(target-camera,up))
     screenshot.doScreenshot(nil,nil,'/settings/hotw_stutter_'..cases[index][1]..'_'..index,'png')
    end
   end
   currentCase={model=cases[index][1],config=cases[index][2],wheel=require('hotw/wheelSettings').currentKey(),
    shifter=deepcopy(require('hotw/shifterTarget').diagnostics()),seat=require('hotw/seatAnchor').diagnostics(),props={},references=data.cameraRefNodes}
   for _,p in pairs(data.props or{})do
    if (p.mesh or''):lower():find('shift',1,true)or(p.func or''):lower():find('gear',1,true)then
     currentCase.props[#currentCase.props+1]={mesh=p.originalMesh or p.mesh,func=p.func,pid=p.pid}
    end
   end
   currentCase.target=require('hotw/shifterTarget').position(vehicle)
   if label=='contacts'then
    currentCase.flexbodies={};currentCase.nodes={}
    for _,f in pairs(data.flexbodies or{})do currentCase.flexbodies[#currentCase.flexbodies+1]={mesh=f.originalMesh or f.mesh,disabled=f.disabled,hidden=f.hidden}end
    for _,n in pairs(data.nodes or{})do if n.name and(n.name=='f7r'or n.name=='f7l'or n.name=='f8r')then currentCase.nodes[#currentCase.nodes+1]={name=n.name,cid=n.cid,pos=n.pos:toTable()}end end
   end
   if currentCase.target then currentCase.target=(currentCase.target-vehicle:getPosition()):toTable()end
   initialPosition=vec3(vehicle:getPosition());missing=0
   vehicle:queueLuaCommand("controller.mainController.setGearboxMode('arcade');electrics.setIgnitionLevel(3);input.event('parkingbrake',0,1);input.event('brake',0,1);input.event('throttle',.65,1)")
   nextStage(7)
  elseif stage==7 then
   if not require('hotw/fullBodyRenderer').isDrawing()then missing=missing+1 end
   if elapsed-at>9 then
    currentCase.distance=(vehicle:getPosition()-initialPosition):length();currentCase.missingFrames=missing
    currentCase.after=require('hotw/fullBodyRenderer').diagnostics();currentCase.targetAfter=require('hotw/shifterTarget').diagnostics()
    report.vehicles[#report.vehicles+1]=deepcopy(currentCase);checkpoint();nextVehicle()
   end
  end
  if elapsed>300 then error('Stutter/vehicle probe timed out at stage '..stage)end
 end)
 if not ok then
  recording=false;report.error=tostring(err);report.stage=stage;report.finished=true;checkpoint();nextStage(99)
 end
end
return M
