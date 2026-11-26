-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local function newInstance(require,player)
local M={}

local function world(frame,value)
  return frame.origin+frame.rotation*vec3(value[1],value[2],value[3])
end

local function label(point,side,name,value,color)
  local text=string.format('%s %s  %.3f  %.3f  %.3f',side,name,value[1],value[2],value[3])
  pcall(function()
    debugDrawer:drawTextAdvanced(point,String(text),color,true,false,ColorI(0,0,0,170))
  end)
end

local function leverTarget(frame,debug,side,name,contact)
  if not contact then return end
  local point=world(frame,contact)
  local color=ColorF(1,.75,0,1)
  if debug.targets then debugDrawer:drawSphere(point,.016,color,false) end
  if debug.values then label(point,side or '',name,contact,color) end
end

function M.draw(values)
  local preferences=require('hotw/uiSettings').get()
  local debug=preferences.debug
  if not debug.enabled or type(values)~='table' then return end
  local actor=require('hotw/animatedActor')
  local body=require('hotw/fullBodyRenderer')
  local skeleton,frame=body.getDebugSkeleton()
  if not skeleton then frame=actor.getFrame() end
  if not frame then return end
  local clipIK=require('hotw/clipIK')
  local shift=require('hotw/shiftAnimation').diagnostics()
  local handbrake=require('hotw/handbrakeAnimation').diagnostics()
  leverTarget(frame,debug,shift.leverSide,'gear lever',shift.contact)
  leverTarget(frame,debug,handbrake.side,'handbrake',handbrake.target)
  local edit,positions=actor.getEditorState()
  if not skeleton then
    local ok
    if edit and positions then ok,skeleton=pcall(clipIK.debugEditorSkeleton,edit,positions,frame.steeringAngle)
    else ok,skeleton=pcall(clipIK.debugSkeleton,values,frame.steeringAngle) end
    if not ok or not skeleton then return end
  end
  if debug.skeleton then
    for index,bone in ipairs(skeleton.bones or {}) do
      local point=world(frame,bone.position)
      local color=bone.side=='L' and ColorF(0,.75,1,1) or bone.side=='R' and ColorF(1,.25,.12,1) or ColorF(.75,.75,.75,.75)
      if bone.parent and bone.parent>0 and skeleton.bones[bone.parent] then
        debugDrawer:drawCylinder(world(frame,skeleton.bones[bone.parent].position),point,bone.major and .0035 or .0014,color,false)
      end
      debugDrawer:drawSphere(point,bone.major and .008 or .003,color,false)
    end
  end
  for _,side in ipairs({'L','R'}) do
    local pose=skeleton[side]
    local color=side=='L' and ColorF(0,.75,1,1) or ColorF(1,.25,.12,1)
    local shoulder,elbow,wrist,target=world(frame,pose.shoulder),world(frame,pose.elbow),world(frame,pose.wrist),world(frame,pose.target)
    if debug.targets then
      debugDrawer:drawSphere(target,.016,ColorF(1,.75,0,1),false)
      debugDrawer:drawLine(wrist,target,ColorF(1,.75,0,1),false)
    end
    if debug.values then
      label(shoulder,side,'shoulder',pose.shoulder,color)
      label(elbow,side,'elbow',pose.elbow,color)
      label(target,side,'target',pose.target,ColorF(1,.75,0,1))
    end
    local foot=skeleton.feet and skeleton.feet[side]
    if foot and foot.target then
      local point=world(frame,foot.target)
      if debug.targets then
        debugDrawer:drawSphere(point,.012,ColorF(1,.75,0,1),false)
        debugDrawer:drawLine(world(frame,foot.contact),point,color,false)
      end
      if debug.values then label(point,side,'pedal',foot.target,color) end
    end
  end
end

return M
end
local instance=newInstance(require,0)
instance.newInstance=newInstance
return instance
