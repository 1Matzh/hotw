-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={dependencies={'hotw'}}
local renderer=require('hotw/fullBodyRenderer')
local editor=require('hotw/leverSettings').handbrake
local brake=require('hotw/handbrakeAnimation')
local files=require('hotw/calibrationFiles')
local stage,elapsed,at=0,0,0
local result={}
local contactFailures={}
local lever,original,hands,key,side,session,baseline,engagedTarget
local observed,rotations={},{}
local values={position={.017,-.028,.032},rotation={0,0,0},gripRotation={18,-104,-24},closure=.4}
local editorWrist,toggleReached
local cases={
  {model='miramar',config='base_ute_M',shiftSide='L',brake='miramar_parkingbrake'},
  {model='miramar',config='ute_export_M_early',shiftSide='R',brake='miramar_parkingbrake_LHD'},
  {model='bluebuck',config='291m_2door',shiftSide='R',method='flexbody grip'},
  {model='bluebuck',config='291a_2door',shiftSide='R',method='prop grip'},
  {model='slivki',config='Silvia Wang 808 (M)',brake='slivki_parkingbrake_drift2'},
}
local caseIndex=0
local shiftSession

local function advance(nextStage)
  stage,at=nextStage,elapsed
  log('I','hotwHandbrakeTest','stage '..stage)
end

local function finish(errorMessage)
  result.finished,result.success,result.error=true,errorMessage==nil,errorMessage
  jsonWriteFile('/settings/hotw_handbrake_validation.json',result,true)
  stage=99
end

local function input(vehicle,value)
  vehicle:queueLuaCommand("input.event('parkingbrake',"..value..",1)")
end

local function bone(name)
  local raw,expected=renderer.getNativeBone(name)
  assert(raw and expected,'Missing native hand pose')
  local numbers={}
  for token in raw:gmatch('%S+')do numbers[#numbers+1]=tonumber(token)end
  assert(#numbers==7,'Incomplete native hand transform')
  local position=vec3(numbers[1],numbers[2],numbers[3])
  assert((position-vec3(expected[4],expected[8],expected[12])):length()<.002,'Native wrist missed the evaluated pose')
  return position,expected
end

local function hand(which) return bone('hand.'..which) end

local function target(d)
  return vec3(d.target[1],d.target[2],d.target[3])
end

local function nextVehicle()
  caseIndex=caseIndex+1
  local case=cases[caseIndex]
  if not case then finish(#contactFailures>0 and table.concat(contactFailures,'\n') or nil);return end
  log('I','hotwHandbrakeTest',case.model..' '..case.config)
  core_vehicles.replaceVehicle(case.model,{config='vehicles/'..case.model..'/'..case.config..'.pc'})
  advance(20)
end

function M.onUpdate(dt)
  if stage==99 then return end
  if core_gamestate and core_gamestate.loading and core_gamestate.loading()then return end
  elapsed=elapsed+(dt or 0)
  local ok,err=pcall(function()
    local vehicle=be:getPlayerVehicle(0)
    local d=renderer.diagnostics().handbrake or {}
    local wait=elapsed-at
    if stage==0 and elapsed>4 then
      freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json',nil,nil,false)
      advance(1)
    elseif stage==1 and wait>10 then
      local ui=require('hotw/uiSettings');local options=ui.state()
      options.general.enabled=true;options.general.motionBlurMask=false;options.general.limitLimbStretch=false
      options.animation.handbrake=true;options.animation.relaxed=false;options.animation.horn=false
      options.visibility.hands=true;options.visibility.arms=true
      assert(ui.apply(options).success)
      assert(require('hotw/characters').select('default').success)
      core_vehicles.replaceVehicle('bx',{})
      advance(2)
    elseif stage==2 then
      if d.mesh=='bx_parkingbrake' or d.mesh=='bx_parkingbrake_rhd' then
        assert(not d.stage and not d.held,'Driver reached for the brake at spawn: '..jsonEncode(d))
      end
      if wait<=10 or not vehicle then return end
      vehicle:queueLuaCommand("electrics.setIgnitionLevel(0);input.event('steering',0,1)")
      vehicle:queueLuaCommand("input.state.parkingbrake.val=0")
      advance(10)
    elseif stage==10 and wait>.4 then
      assert(not d.stage and not d.held and d.input<.04,'Baseline brake was not released')
      vehicle:queueLuaCommand("input.state.parkingbrake.val=1")
      advance(11)
    elseif stage==11 then
      assert(not d.stage and not d.held,'Mechanical engagement without command triggered a reach')
      if wait<=.8 then return end
      assert(d.input>=.9,'The parking brake did not engage in the spawn-state simulation')
      result.spawnBrakeIgnored=true
      vehicle:queueLuaCommand("input.state.parkingbrake.val=0")
      advance(3)
    elseif stage==3 and wait>2 then
      assert(renderer.isDrawing() and d.available,'BX handbrake prop not detected: '..jsonEncode(d))
      assert(d.mesh=='bx_parkingbrake' or d.mesh=='bx_parkingbrake_rhd','Wrong handbrake prop: '..tostring(d.mesh))
      lever=assert(editor.state());key,side=lever.key,lever.side
      assert(lever.available and (side=='R' or side=='L'))
      hands=deepcopy(files.get('hands',true));original=deepcopy(lever.values.handbrake)
      baseline=hand(side)
      input(vehicle,1);advance(4)
    elseif (stage==4 or stage==5) then
      if d.stage=='hold' and stage==4 then
        assert(d.contactError and d.contactError<.001,'Missed the live lever: '..jsonEncode(d))
        assert((hand(side)-baseline):length()>.12,'Reach never left the wheel')
        observed[stage]=target(d)
      elseif stage==5 and d.target then observed[stage]=target(d) end
      if stage==4 and wait>2 then
        assert(observed[stage] and d.stage=='hold' and d.transition==1,'Hand released the applied brake early')
        assert(d.contactError and d.contactError<.001,'Lost contact during sustained braking')
        engagedTarget=observed[stage]
        input(vehicle,0);advance(5)
      elseif stage==5 and wait>1 then
        assert(observed[stage],'No lever contact during return')
        assert(not d.stage and (hand(side)-baseline):length()<.03,'Hand did not return to the wheel')
        local travel=(engagedTarget-observed[stage]):length()
        assert(travel>.015,'Contact did not follow the physical prop rotation')
        result.lever={mesh=d.mesh,side=side,travel=travel,apply=true,heldForSeconds=2,release=true}
        vehicle:queueLuaCommand("controller.mainController.smartParkingBrake(1,0)")
        advance(12)
      end
    elseif stage==12 and wait>2 then
        assert(d.stage=='hold' and d.held and d.input>=.9,'Smart handbrake did not hold: '..jsonEncode(d))
        vehicle:queueLuaCommand("controller.mainController.smartParkingBrake(0,0)")
        advance(13)
    elseif stage==13 and wait>.7 then
        assert(not d.stage and not d.held and d.input>=.9,'Hand followed the latch after releasing the button: '..jsonEncode(d))
        assert((hand(side)-baseline):length()<.03,'Hand did not return to the wheel with the brake latched')
        result.lever.smartReleaseWhileLatched=true
        vehicle:queueLuaCommand("input.toggleEvent('parkingbrake')")
        advance(14)
    elseif stage==14 then
        toggleReached=toggleReached or d.stage=='hold'
        if wait<=1 then return end
        assert(toggleReached and not d.stage and d.input<.04,'Discrete toggle did not reach and release')
        result.lever.discreteToggle=true
        local opened=extensions.hotw.openHandbrakeEditor();assert(opened.success and opened.session)
        session=opened.session
        assert(extensions.hotw.previewHandbrakeEditor(session,{handbrake=values}).success)
        advance(6)
    elseif stage==6 and wait>.25 then
      assert(d.stage=='editor' and d.contactError and d.contactError<.001,'Editor grip did not reach the lever')
      local wrist,rotation=hand(side);editorWrist=wrist;rotations.saved=deepcopy(rotation)
      local translated=deepcopy(values);translated.position[1]=values.position[1]-.08
      assert(extensions.hotw.previewHandbrakeEditor(session,{handbrake=translated}).success)
      advance(16)
    elseif stage==16 and wait>.25 then
      local wrist,rotation=hand(side)
      assert((wrist-editorWrist):length()>.07,'Position edit did not move the hand')
      for _,index in ipairs({1,2,3,5,6,7,9,10,11})do
        assert(math.abs(rotation[index]-rotations.saved[index])<.01,'Position edit rotated the hand')
      end
      assert(extensions.hotw.previewHandbrakeEditor(session,{handbrake=values}).success)
      advance(17)
    elseif stage==17 and wait>.25 then
      assert(extensions.hotw.closeHandbrakeEditor(session,true).success,'Save failed')
      local saved=jsonReadFile('/settings/hotw/hands.json')
      assert(files.same(saved.handbrakes[key][side],values),'File differs from editor values')
      local debug=extensions.hotw.getDebugValues()
      assert(debug.handbrake.key==key and debug.handbrake.hasSavedConfiguration,'Settings diagnostics missed the saved handbrake')
      for field,data in pairs(hands)do
        if field~='handbrakes' and field~='schema' then assert(files.same(data,saved[field]),'Changed other calibration: '..field) end
      end
      brake.reset();files.clear()
      advance(7)
    elseif stage==7 and wait>.25 then
      local reopened=extensions.hotw.openHandbrakeEditor()
      assert(reopened.success and reopened.hasSavedConfiguration and files.same(values,reopened.values.handbrake),'Reloaded values differ')
      session=reopened.session;advance(8)
    elseif stage==8 and wait>.25 then
      local _,rotation=hand(side)
      for _,index in ipairs({1,2,3,5,6,7,9,10,11})do
        assert(math.abs(rotation[index]-rotations.saved[index])<.01,'Native hand rotated after reload')
      end
      assert(extensions.hotw.resetHandbrakeEditor(session).success and editor.current().closure==0,'Reset failed')
      assert(extensions.hotw.closeHandbrakeEditor(session,false).success and files.same(editor.current(),values),'Cancel did not restore saved adjustments')
      result.calibration={saved=true,reloaded=true,nativeRotation=true,resetAndCancel=true,positionKeepsAngle=true}
      files.save('hands',hands)
      core_vehicles.replaceVehicle('etk800',{});advance(9)
    elseif stage==9 and wait>8 then
      assert(renderer.isDrawing() and not editor.state().available,'An ETK 800 electronic parking brake was treated as a lever')
      result.electronicParkingBrakeSkipped=true
      local ui=require('hotw/uiSettings');local options=ui.state();options.debug.enabled=true
      assert(ui.apply(options).success)
      result.vehicles={}
      nextVehicle()
    elseif stage==20 and wait>5 then
      local case=cases[caseIndex]
      assert(renderer.isDrawing(),'No driver for '..case.config)
      if case.brake then
        assert(d.mesh==case.brake and d.target,'Wrong brake target for '..case.config..': '..jsonEncode(d))
        local data=core_vehicle_manager.getVehicleData(vehicle:getID()).vdata
        local definition
        for _,p in pairs(data.props)do if (p.originalMesh or p.mesh)==d.mesh then definition=p;break end end
        assert(definition,'No native prop for '..case.brake)
        local transform=vehicle:getProp(definition.pid):getLiveTransformWorld()
        local frame=renderer.getPresentationFrame()
        local targetWorld=frame.origin+frame.rotation*target(d)
        local root=transform:getColumn(3)+vehicle:getPosition()
        local delta=targetWorld-root
        local gripLocal={delta:dot(transform:getColumn(0)),delta:dot(transform:getColumn(1)),delta:dot(transform:getColumn(2))}
        local expected=jsonReadFile('/hotw/handbrakeContacts.json').props[d.mesh]
        assert((vec3(gripLocal)-vec3(expected)):length()<.003,'Brake marker missed measured grip')
        result.vehicles[case.config]={brake=d.mesh,grip=gripLocal}
      end
      if case.shiftSide then
        local sh=require('hotw/shiftAnimation').diagnostics()
        assert(sh.leverSide==case.shiftSide and sh.target.column and sh.contact,'Column shifter not detected: '..jsonEncode(sh))
        assert(not case.method or sh.target.method==case.method,'Wrong shifter contact method')
        local opened=extensions.hotw.openLeverEditor();assert(opened.success and opened.session,'Column editor unavailable')
        shiftSession=opened.session;advance(21)
      else
        input(vehicle,1);advance(22)
      end
    elseif stage==21 and wait>.5 then
      local case=cases[caseIndex];local which=case.shiftSide
      local sh=require('hotw/shiftAnimation').diagnostics()
      assert(sh.stage=='editor' and sh.contactError,'Column preview did not reach')
      local shoulder,elbow,wrist=bone('upper_arm.'..which),bone('forearm.'..which),hand(which)
      local report=result.vehicles[case.config]or{}
      report.shiftSide=which;report.shifter=sh.target.key;report.contactError=sh.contactError
      report.upper=(elbow-shoulder):length();report.lower=(wrist-elbow):length()
      result.vehicles[case.config]=report
      if sh.contactError>=.005 then
        contactFailures[#contactFailures+1]='Column grip is too far from the lever: '..jsonEncode(report)
      end
      assert(extensions.hotw.closeLeverEditor(shiftSession,false).success)
      nextVehicle()
    elseif stage==22 and wait>.6 then
      assert(d.held and d.stage=='hold' and d.contactError and d.contactError<.002,'Modded handbrake grip missed the handle: '..jsonEncode(d))
      result.vehicles[cases[caseIndex].config].animation=true
      input(vehicle,0);advance(23)
    elseif stage==23 and wait>.6 then
      assert(not d.held and not d.stage,'Modded handbrake did not release')
      nextVehicle()
    end
    assert(elapsed<180,'Timed out at stage '..stage)
  end)
  if not ok then finish(tostring(err))end
end

return M
