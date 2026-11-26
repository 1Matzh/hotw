-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
local path='/settings/hotw/interface.json'
local current,players,views

local function defaults()
  return {
    general={enabled=true,motionBlurMask=true,motionBlurMaskSize=1,limitLimbStretch=false,language='auto'},
    visibility={hands=true,arms=true,body=true,upperBody=true,lowerBody=true,head=true},
    animation={eyes=true,headPhysics=true,headMovement=false,headView=true,headStraight=true,headTilt=0,steering=true,pedals=true,shifting=true,handbrake=true,horn=true,relaxed=false},
    debug={enabled=false,values=true,targets=true,skeleton=true,wheel=false,mask=false}
  }
end

local function boolean(value,fallback)
  if type(value)=='boolean' then return value end
  return fallback
end
local function number(value,lo,hi,fallback)
  return type(value)=='number' and value==value and value>=lo and value<=hi and value or fallback
end

local function validate(value)
  local base=defaults()
  value=type(value)=='table' and value or {}
  local visibility=type(value.visibility)=='table' and value.visibility or {}
  local debug=type(value.debug)=='table' and value.debug or {}
  local animation=type(value.animation)=='table' and value.animation or {}
  local general=type(value.general)=='table' and value.general or {}
  local oldBody=boolean(visibility.body,true)
  return {
    general={enabled=boolean(general.enabled,true),motionBlurMask=boolean(general.motionBlurMask,true),motionBlurMaskSize=number(general.motionBlurMaskSize,.05,2,1),limitLimbStretch=boolean(general.limitLimbStretch,false),language=require('hotw/language').valid(general.language)},
    visibility={
      hands=boolean(visibility.hands,base.visibility.hands),
      arms=boolean(visibility.arms,base.visibility.arms),
      body=boolean(visibility.body,base.visibility.body),
      upperBody=boolean(visibility.upperBody,oldBody),
      lowerBody=boolean(visibility.lowerBody,oldBody),
      head=boolean(visibility.head,base.visibility.head)
    },
    animation={eyes=boolean(animation.eyes,true),headPhysics=boolean(animation.headPhysics,true),headMovement=boolean(animation.headMovement,false),headView=boolean(animation.headView,true),headStraight=boolean(animation.headStraight,true),
      headTilt=number(animation.headTilt,-30,30,0),steering=boolean(animation.steering,true),
      pedals=boolean(animation.pedals,true),shifting=boolean(animation.shifting,true),handbrake=boolean(animation.handbrake,true),horn=boolean(animation.horn,true),relaxed=boolean(animation.relaxed,false)},
    debug={
      enabled=boolean(debug.enabled,base.debug.enabled),
      values=boolean(debug.values,base.debug.values),
      targets=boolean(debug.targets,base.debug.targets),
      skeleton=boolean(debug.skeleton,base.debug.skeleton),
      wheel=boolean(debug.wheel,base.debug.wheel),
      mask=boolean(debug.mask,false)
    }
  }
end

local function load()
  if current then return end
  local file=jsonReadFile(path)
  current=validate(type(file)=='table' and file.settings or nil)
  players,views={},{}
  if type(file)=='table' and type(file.players)=='table' then
    for key,value in pairs(file.players)do players[key]=validate(value) end
  end
end

function M.get(player)
  load()
  local key=player and player~=0 and tostring(player)
  if not key or not players[key] then return current end
  if not views[key] then
    local value=players[key]
    local general=deepcopy(current.general)
    general.limitLimbStretch=value.general.limitLimbStretch
    views[key]={general=general,visibility=value.visibility,animation=value.animation,debug=value.debug}
  end
  return views[key]
end

function M.state(player)
  local result=deepcopy(M.get(player))
  result.success=true
  result.localization=require('hotw/language').state(current.general.language)
  return result
end

function M.apply(value,player,roster)
  load()
  local previousSize=current.general.motionBlurMaskSize
  local ok,result=pcall(function()
    local edited=validate(value)
    local main,others=edited,deepcopy(players)
    if player and player~=0 then
      main=deepcopy(current)
      main.general=deepcopy(edited.general)
      main.general.limitLimbStretch=current.general.limitLimbStretch
      local key=tostring(player)
      others[key]=edited
    else
      -- Existing drivers keep their settings when P1 edits an inherited
      -- setting. Global settings still follow the main document.
      for _,active in ipairs(roster or {})do
        local key=tostring(active)
        if active~=0 and not others[key] then others[key]=deepcopy(current) end
      end
    end
    FS:directoryCreate('/settings/hotw',true)
    assert(jsonWriteFile(path,{schema=1,settings=main,players=next(others) and others or nil},true)~=false,'Could not save interface settings.')
    local verify=assert(jsonReadFile(path),'Could not save interface settings.')
    assert(verify.schema==1 and verify.settings,'Could not verify interface settings.')
    current,players,views=nil,nil,nil
    return M.state(player)
  end)
  if ok and current.general.motionBlurMaskSize~=previousSize then
    local mask=package.loaded['hotw/motionBlurMask']
    if mask and mask.preview then mask.preview()end
  end
  return ok and result or {success=false,message=tostring(result)}
end

function M.clearSession()
  current,players,views=nil,nil,nil
end

function M.forPlayer(player)
  return {get=function()return M.get(player)end,state=function()return M.state(player)end,validate=validate}
end

M.validate=validate
return M
