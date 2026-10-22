-- Development-only native shader and grip regression; never distributed.
local M={};M.dependencies={'hotw'}
local request,stage,elapsed,at=nil,0,0,0
local result={finished=false,success=false}
local mask=require('hotw/motionBlurMask')
local update=mask.update
local lease
local function nextStage(n)stage=n;at=elapsed end
local function capture(name)screenshot.doScreenshot(nil,nil,'/settings/hotw_interface_'..name,'png')end
function M.uiResult(value)result.ui=value end
function M.onExtensionLoaded()
  request=jsonReadFile('/settings/hotw_hand_anchor_request.json');FS:removeFile('/settings/hotw_hand_anchor_request.json')
  if not request or request.expires<os.time()then request=nil end
end
function M.onUpdate(dt)
  if not request or result.finished then return end
  elapsed=elapsed+(dt or 0)
  local ok,err=pcall(function()
    local vehicle=be:getPlayerVehicle(0)
    if stage==0 and elapsed>4 then freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json');nextStage(1)
    elseif stage==1 and elapsed-at>20 and vehicle then core_vehicles.replaceVehicle('scintilla',{});nextStage(2)
    elseif stage==2 and elapsed-at>15 then
      assert(require('hotw/fullBodyRenderer').isDrawing(),'Driver missing')
      assert(not extensions.pmDepthMask,'Standalone mask must be isolated for this regression')
      settings.setValue('PostFXMotionBlurEnabled',true);settings.setValue('PostFXMotionBlurStrength',1.5);settings.setValue('PostFXMotionBlurPlayerVehicle',true)
      vehicle:queueLuaCommand("electrics.setIgnitionLevel(0);input.event('parkingbrake',0,1);input.event('throttle',0,1)")
      mask.clear();mask.update=function()end;nextStage(3)
    elseif stage==3 and elapsed-at>2 then
      local v=vehicle:getDirectionVector()*35;vehicle:applyClusterVelocityScaleAdd(vehicle:getRefNodeId(),0,v.x,v.y,v.z);nextStage(4)
    elseif stage==4 and elapsed-at>1 then
      capture('mask_unprotected');result.speed=vehicle:getVelocity():length();nextStage(5)
    elseif stage==5 and elapsed-at>1 then mask.update=update;nextStage(6)
    elseif stage==6 and elapsed-at>1 then
      result.mask=mask.diagnostics();assert(result.mask.active and not result.mask.error,'Mask failed: '..jsonEncode(result.mask))
      capture('mask_protected');nextStage(7)
    elseif stage==7 and elapsed-at>1 then settings.setValue('PostFXMotionBlurEnabled',false);nextStage(8)
    elseif stage==8 and elapsed-at>1 then
      assert(not mask.diagnostics().active,'Mask must disable with native blur');capture('mask_reference');nextStage(9)
    elseif stage==9 and elapsed-at>2 then
      core_vehicles.replaceVehicle('etkc',{config=jsonReadFile('/hotw/testing/etk-sequential.pc')});nextStage(10)
    elseif stage==10 and elapsed-at>12 then
      local settings=require('hotw/leverSettings');lease=settings.open().session;assert(lease,'No lever editor')
      assert(settings.preview(lease,{lever={position={0,0,0},rotation={0,0,0},gripRotation={0,0,0}}}).success);nextStage(11)
    elseif stage==11 and elapsed-at>1 then
      capture('lever_zero');nextStage(12)
    elseif stage==12 and elapsed-at>1 then
      require('hotw/leverSettings').preview(lease,{lever={position={0,0,0},rotation={0,0,0},gripRotation={0,-120,0}}});nextStage(13)
    elseif stage==13 and elapsed-at>1 then
      capture('lever_twist_negative');local d=require('hotw/shiftAnimation').diagnostics()
      assert(d.contactError and d.contactError<.0001,'Negative twist lost contact');result.negative=d.contactError;nextStage(14)
    elseif stage==14 and elapsed-at>1 then
      require('hotw/leverSettings').preview(lease,{lever={position={0,0,0},rotation={0,0,0},gripRotation={0,120,0}}});nextStage(15)
    elseif stage==15 and elapsed-at>1 then
      capture('lever_twist_positive');local d=require('hotw/shiftAnimation').diagnostics()
      assert(d.contactError and d.contactError<.0001,'Positive twist lost contact');result.positive=d.contactError;nextStage(16)
    elseif stage==16 and elapsed-at>1 then
      require('hotw/leverSettings').close(lease,false);guihooks.trigger('HotwVisibilityOptionsTest');nextStage(17)
    elseif stage==17 and result.ui then
      assert(result.ui.success,jsonEncode(result.ui));result.finished=true;result.success=true
    elseif stage==17 and elapsed-at>65 then error('Interface test timed out')end
    assert(elapsed<190,'Mask regression timed out')
  end)
  if not ok then result.finished=true;result.error=tostring(err);result.stage=stage end
  if result.finished then mask.update=update;jsonWriteFile('/settings/hotw_hand_anchor_result.json',result,true)end
end
function M.onExtensionUnloaded()mask.update=update end
return M
