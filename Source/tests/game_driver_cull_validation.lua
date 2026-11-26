-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Diagnostic completion is not a visibility pass: inspect paired screenshots.
local M={dependencies={'hotw'}}
local renderer=require('hotw/fullBodyRenderer')
local stage,time,at=0,0,0
local result={success=false,visibilityVerified=false,characters={},samples={},build=jsonReadFile('/hotw/driver-cull-build.json')}
local ids=result.build.characters or {'default','legacy_cull','ada'}
local character,sample,phase=1,1,0
local frame,head,body,foot,positions,actor
local token=tostring(os.time())
local function xyz(v)return {v.x,v.y,v.z}end
local function advance(n)stage=n;at=time end
local function finish(err)
 if actor then pcall(function()actor:setHidden(false)end)end
 local vehicle=be:getPlayerVehicle(0);if vehicle then vehicle:setMeshAlpha(1,'',false)end
 result.success=not err;result.error=err and tostring(err);result.finished=true
 result.note='Capture completion only. Compare visible/hidden PNGs before concluding native visibility.'
 jsonWriteFile('/settings/hotw_driver_cull_validation.json',result,true);stage=99
end
local function box(b)
 local lo,hi=b.minExtents,b.maxExtents
 return {lo.x,lo.y,lo.z,hi.x,hi.y,hi.z}
end
local function photo(suffix)
 local name='hotw_cull_'..token..'_'..ids[character]..'_'..sample..'_'..suffix
 screenshot.doScreenshot(nil,nil,'/settings/'..name,'png');return name
end
local function nativeShape()
 local definition=assert(scenetree.findObject('hotwFullBodyDefinition'))
 local path=definition:getField('shapeFile',0)
 local preview=ShapePreview();preview:setObjectModel(path)
 local info=assert(preview:getTSShapeInfo(),'Native TSShape metadata unavailable')
 local details={}
 for _,d in ipairs(info.details or {})do details[#details+1]={name=d.meshName,size=d.size}end
 local value={path=path,details=details,detailCount=preview:getDetailLevelCount(),objectBox=box(actor:getObjBox()),
  shapeBounds=tostring(info.bounds),shapeRadius=tostring(info.radius)}
 preview:clearShape();return value
end
local function prepareSweep()
 actor=assert(scenetree.findObject('hotwFullBodyDriver'))
 local characterData=assert(require('hotw/characters').find(ids[character]))
 local model=assert(readFile(characterData.model)):gsub('\r\n','\n')
 assert(hashStringSHA256(model):lower()==result.build.expectedModelHashes[ids[character]],'An installed download overrides this diagnostic model: '..ids[character])
 local d=renderer.diagnostics();assert(d.drawing and d.character==ids[character] and not d.interior,'External actor not ready')
 if not frame then
  local f=assert(renderer.getPresentationFrame());frame={origin=vec3(f.origin),rotation=quat(f.rotation)}
  local _,a=renderer.getNativeHead();head=frame.origin+frame.rotation*vec3(a[4],a[8],a[12])
  body=frame.origin+frame.rotation*vec3(0,.28,-.07)
  local _,f=renderer.getNativeFoot('R');foot=frame.origin+frame.rotation*vec3(f[4],f[8],f[12])
  positions={}
  for _,focus in ipairs({'foot'})do
   for _,direction in ipairs({vec3(1,0,0),vec3(0,-1,0)})do
    for _,distance in ipairs({.35,.06})do
     positions[#positions+1]={focus=focus,direction=direction,distance=distance}
    end
   end
  end
  for _,focus in ipairs({'head','body'})do positions[#positions+1]={focus=focus,direction=vec3(0,-1,0),distance=.15}end
 end
 result.characters[ids[character]]={native=nativeShape(),diagnostics=deepcopy(d)}
 sample=1;phase=0;advance(4)
end
local function place()
 local item=positions[sample];local target=item.focus=='foot'and foot or item.focus=='head'and head or body
 local p=target+frame.rotation*item.direction*item.distance
 local q=quatFromDir(target-p,frame.rotation*vec3(0,0,1))
 commands.setFreeCamera();core_camera.setPosRot(0,p.x,p.y,p.z,q.x,q.y,q.z,q.w)
 actor:setHidden(false);phase=1;at=time
end
local function capture()
 local d=renderer.diagnostics();assert(d.drawing and not d.interior,'Free camera activated interior hiding')
 assert(not actor:isHidden(),'Actor hidden before native cull sample')
 local frustum=Engine.sceneGetCameraFrustum();local wb=actor:getWorldBox()
 local raw,expected=renderer.getNativeHead()
 local entry={character=ids[character],index=sample,focus=positions[sample].focus,distance=positions[sample].distance,
  direction=xyz(positions[sample].direction),camera=xyz(core_camera.getPosition()),cameraQuat=tostring(core_camera.getQuat()),
  objectBox=box(actor:getObjBox()),worldBox=box(wb),frustumOutside=frustum:isBoxOutside(wb),
  motionBounds=deepcopy(renderer.getMotionBounds()),nativeHead=raw,expectedHead=deepcopy(expected),
  drawing=d.drawing,interior=d.interior,hidden=actor:isHidden(),visibleImage=photo('visible')}
 result.samples[#result.samples+1]=entry
 -- Screenshots are queued for rendering. Keep this visibility state across
 -- frames before hiding the actor for its matched image control.
 phase=2;at=time
end
function M.onUpdate(dt)
 if stage==99 then return end
 -- Mission loading is asynchronous and can outlast the setup delays. Never
 -- advance capture stages while BeamNG still has a loading-screen request.
 if core_gamestate and core_gamestate.loading and core_gamestate.loading()then return end
 time=time+(dt or 0)
 local ok,err=pcall(function()
  local vehicle=be:getPlayerVehicle(0)
  if stage==0 and time>4 then
   freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json',nil,nil,false);advance(1)
  elseif stage==1 and time-at>15 then core_vehicles.replaceVehicle('etk800',{});advance(2)
  elseif stage==2 and time-at>10 and vehicle then
   local ui=require('hotw/uiSettings');local values=ui.state()
   values.general.enabled=true;values.general.motionBlurMask=false
   for _,k in ipairs({'head','upperBody','lowerBody','arms','hands'})do values.visibility[k]=true end
   for _,k in ipairs({'eyes','headPhysics','headMovement','steering','pedals','shifting','horn','relaxed'})do values.animation[k]=false end
   values.animation.headStraight=true;values.debug.enabled=false;assert(ui.apply(values).success)
   local p=require('hotw/passengers');for _,seat in ipairs(p.state().seats)do if not seat.driver then p.setSeat(seat.id,false)end end
   local s=require('hotw/sizeSettings')
   for _,k in ipairs({'body','hands','feet'})do local state=s.state();assert(s.apply(k,1,state.key).success)end
   vehicle:queueLuaCommand([[electrics.setIgnitionLevel(0);input.event('parkingbrake',1,1);electrics.horn(false)]])
   vehicle:setMeshAlpha(0,'',false)
   assert(require('hotw/characters').select(ids[character]).success)
   commands.setFreeCamera();advance(3)
  elseif stage==3 and time-at>4 then prepareSweep()
  elseif stage==4 then
   if phase==0 then place()
   elseif phase==1 and time-at>.45 then capture()
   elseif phase==2 and time-at>.3 then
    actor:setHidden(true);phase=3;at=time
   elseif phase==3 and time-at>.45 then
    assert(actor:isHidden(),'Hidden screenshot control was overridden')
    result.samples[#result.samples].hiddenImage=photo('hidden');phase=4;at=time
   elseif phase==4 and time-at>.3 then
    actor:setHidden(false);sample=sample+1;phase=0
    if sample>#positions then
     character=character+1
     if character<=#ids then assert(require('hotw/characters').select(ids[character]).success);advance(3)
     else
      character=1;sample='first_person';assert(require('hotw/characters').select('default').success)
      commands.setGameCamera();core_camera.setByName(0,'occupant.FL',false);advance(5)
     end
    end
   end
  elseif stage==5 and time-at>4 then
   actor=assert(scenetree.findObject('hotwFullBodyDriver'))
   local d=renderer.diagnostics();assert(d.interior and d.drawing,'First-person body did not remain active')
   result.firstPerson={diagnostics=deepcopy(d),image=photo('intended_head_hiding')};advance(6)
  elseif stage==6 and time-at>1 then finish()
  end
  if time>240 then error('Camera diagnostic timeout at stage '..stage)end
 end)
 if not ok then finish(err)end
end
return M
