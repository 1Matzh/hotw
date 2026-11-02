-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Expiring official shifter probe/regression; excluded from release archives.
local M={};M.dependencies={'hotw'}
local cases={{'etki','2400i_M'},{'etki','2400i_A'},{'roamer','i6_m'},{'roamer','v8'},
 {'citybus','base'},{'utv','base'},{'sbr','base_RWD_M'},{'sbr','base_RWD_DCT'},
 {'sunburst2','base_EU_M'},{'bx','200bx_base_M'},{'bx','240bx_coupe_dx_M'},
 {'miramar','base_M'},{'miramar','luxe_A'},{'pessima','DX_M'},{'rockbouncer','rock_crawler'},
 {'miramar','base_ute_M'},{'miramar','ute_export_M_late'},{'pickup','d10_4wd_A'},
 {'van','h15_vanster'},{'bolide','350'},{'etkc','race_DCT'}}
local request,stage,at,elapsed,index=nil,0,0,0,1
local result={finished=false,success=false,cases={}}
local lease,cameraState,visibilityState
local pictures={[1]=true,[4]=true,[6]=true,[8]=true,[9]=true,[10]=true,[15]=true,[16]=true,[17]=true}
local function vector(v)return {v.x,v.y,v.z}end
local function nextStage(n)stage=n;at=elapsed end
local function interesting(n)return n:lower():find('shift',1,true)or n:lower():find('gear',1,true)end
function M.onExtensionLoaded()
 request=jsonReadFile('/settings/hotw_hand_anchor_request.json');FS:removeFile('/settings/hotw_hand_anchor_request.json')
 if not request or request.expires<os.time()then request=nil end
 local focused=jsonReadFile('/hotw/testing/shifter-cases.json')
 if focused then cases=focused;for i=1,#cases do pictures[i]=true end end
end
function M.uiResult(value)result.ui=value end
local function nativeHand()
 local renderer=require('hotw/fullBodyRenderer');assert(renderer.isDrawing(),'Driver failed to draw')
 local raw,expected=renderer.getNativeHand('R');assert(raw and expected,'Native pose constructor unavailable')
 local p={};for n in raw:gmatch('%S+')do p[#p+1]=tonumber(n)end
 assert(#p==7 and(vec3(p[1],p[2],p[3])-vec3(expected[4],expected[8],expected[12])):length()<.002,'Native driver pose differs from IK')
end
local function snapshot(vehicle)
 local data=core_vehicle_manager.getVehicleData(vehicle:getID()).vdata
 local target=require('hotw/shifterTarget');target.bind(data)
 local point=target.position(vehicle)
 local out={model=cases[index][1],config=cases[index][2],target=target.diagnostics(),key=target.key(),
  point=point and vector(point-vehicle:getPosition()),props={},flexbodies={},nodes={},torsionhydros=deepcopy(data.torsionhydros)}
 out.forward=vector(vehicle:getDirectionVector());out.up=vector(vehicle:getDirectionVectorUp())
 for id,n in pairs(data.nodes or {})do out.nodes[tostring(id)]={cid=n.cid,name=n.name,pos=vector(n.pos),partOrigin=n.partOrigin,partPath=n.partPath}end
 for _,p in pairs(data.props or {})do
  local name=p.originalMesh or p.mesh or ''
  if interesting(name)or interesting(p.func or '')or(p.func or ''):find('Axis',1,true)then
   local row={mesh=name,func=p.func,pid=p.pid,idRef=p.idRef,idX=p.idX,idY=p.idY,hidden=p.hidden,disabled=p.disabled,baseRotation=p.baseRotation,baseTranslation=p.baseTranslation,partOrigin=p.partOrigin,partPath=p.partPath}
   local prop=p.pid and vehicle:getProp(p.pid)
   if prop then local mat=prop:getLiveTransformWorld();row.matrix={};for c=0,3 do row.matrix[c+1]=vector(mat:getColumn(c))end
    local ok,world=pcall(function()return prop:getWorldTransform()end)
    if ok then row.worldMatrix={};for c=0,3 do row.worldMatrix[c+1]=vector(world:getColumn(c))end end
   end
   out.props[#out.props+1]=row
  end
 end
 for _,f in pairs(data.flexbodies or {})do
  if interesting(f.originalMesh or f.mesh or '')then
   out.flexbodies[#out.flexbodies+1]={mesh=f.originalMesh or f.mesh,nodes=deepcopy(f._group_nodes),hotwContactNodes=deepcopy(f.hotwContactNodes),pos=f.pos,rot=f.rot,scale=f.scale,partOrigin=f.partOrigin,partPath=f.partPath}
  end
 end
 return out
end
function M.onUpdate(dt)
 if not request or result.finished then return end
 elapsed=elapsed+(dt or 0)
 local ok,err=pcall(function()
  local vehicle=be:getPlayerVehicle(0)
  if stage==0 and elapsed>4 then freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json');nextStage(1)
  elseif stage==1 and elapsed-at>20 and vehicle then
   if index==1 then
    local files=require('hotw/calibrationFiles');local hands=deepcopy(files.get('hands'));hands.shifters={};files.save('hands',hands)
   end
   local c=cases[index];core_vehicles.replaceVehicle(c[1],{config='vehicles/'..c[1]..'/'..c[2]..'.pc'});nextStage(2)
  elseif stage==2 and elapsed-at>5 and vehicle then
   nativeHand()
   local row=snapshot(vehicle);result.cases[#result.cases+1]=row
   if row.model=='citybus'then assert(not row.target.present,'Button selector fabricated a lever')
   else
    assert(row.target.present and row.key,'Real lever missing: '..row.model)
    if row.target.node then
     local found=false
     for _,mesh in ipairs(row.flexbodies)do
      if mesh.mesh==row.key then for _,id in ipairs(mesh.hotwContactNodes or{})do if id==row.target.node then found=true end end end
     end
     assert(found,'Target is not a real knob node: '..row.key)
    else assert(row.target.offset,'Official prop knob centre missing: '..row.key)end
    local editor=require('hotw/leverSettings');local status=editor.state();row.included=status.hasDefaultConfiguration
    local defaults=jsonReadFile('/hotw/handsDefaults.json');local included=defaults.shifters and defaults.shifters[row.key]and defaults.shifters[row.key][status.side]
    if included then
     assert(status.hasDefaultConfiguration and not status.hasSavedConfiguration,'Bundled shifter configuration not loaded')
     assert(require('hotw/calibrationFiles').same(editor.current(),included),'Included shifter pose differs from author calibration')
    end
    row.configuredPose=deepcopy(editor.current())
    lease=editor.open().session;assert(lease)
    if cases[index][3]~='configured'then assert(editor.preview(lease,{lever={position={0,0,0},rotation={0,0,0},gripRotation={0,0,0}}}).success)end
    if row.target.prop then vehicle:queueLuaCommand("controller.mainController.setGearboxMode('realistic');controller.mainController.shiftToGearIndex(2)")end
   end
   local prefs=require('hotw/uiSettings').state();prefs.debug={enabled=true,mask=false,values=false,targets=true,skeleton=false,wheel=false};require('hotw/uiSettings').apply(prefs)
   nextStage(3)
  elseif stage==3 and elapsed-at>2 then
   nativeHand()
   local row=result.cases[#result.cases];local target=require('hotw/shifterTarget');local point=target.position(vehicle)
   if point then
    row.livePoint=vector(point-vehicle:getPosition());row.movement=(vec3(row.livePoint)-vec3(row.point)):length()
    local d=require('hotw/shiftAnimation').diagnostics();row.hand=d.leverSide;row.error=d.contactError
    assert(d.contactError and d.contactError<.0001,'Grip failed to follow '..row.key)
    if pictures[index]then
     local prefs=require('hotw/uiSettings').state();visibilityState=deepcopy(prefs.visibility)
     prefs.visibility.hands=false;prefs.visibility.arms=false;require('hotw/uiSettings').apply(prefs)
     cameraState=core_camera.getContextCameraState('main')
     local forward,up=vehicle:getDirectionVector(),vehicle:getDirectionVectorUp();local right=forward:cross(up)
     local offset=right*(d.leverSide=='R'and .32 or -.32)-forward*.38+up*.32
     core_camera.setByName(0,'free',false);core_camera.setPosition(0,point+offset)
     core_camera.setRotation(vehicle:getID(),quatFromDir(-offset,up));core_camera.setFOV(vehicle:getID(),55)
    end
   end
   nextStage(4)
  elseif stage==4 and elapsed-at>.7 then
   if pictures[index]then screenshot.doScreenshot(nil,nil,'/settings/hotw_interface_target_'..index,'png')end
   nextStage(5)
  elseif stage==5 and elapsed-at>.7 then
   if visibilityState then local prefs=require('hotw/uiSettings').state();prefs.visibility=visibilityState;require('hotw/uiSettings').apply(prefs);visibilityState=nil end
   if cameraState then core_camera.setContextCameraState('main',cameraState);cameraState=nil end
   if lease then require('hotw/leverSettings').close(lease,false);lease=nil end
   index=index+1
   if cases[index]then nextStage(1);at=elapsed-20 else guihooks.trigger('HotwVisibilityOptionsTest');nextStage(6)end
  elseif stage==6 and result.ui then assert(result.ui.success,jsonEncode(result.ui));result.finished=true;result.success=true
  elseif stage==6 and elapsed-at>65 then error('Interface validation timed out')
  end
  assert(elapsed<330,'Shifter regression timed out')
  if stage==4 or stage==5 then local point=require('hotw/shifterTarget').position(vehicle);if point then debugDrawer:drawSphere(point,.012,ColorF(0,1,0,1),true)end end
 end)
 if not ok then result.finished=true;result.error=tostring(err);result.stage=stage end
 if result.finished then jsonWriteFile('/settings/hotw_hand_anchor_result.json',result,true)end
end
return M
