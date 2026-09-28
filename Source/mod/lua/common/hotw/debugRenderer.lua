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

function M.draw(values)
  local preferences=require('hotw/uiSettings').get()
  local debug=preferences.debug
  if not debug.enabled or type(values)~='table' then return end
  local frame=require('hotw/animatedActor').getFrame()
  if not frame then return end
  local ok,skeleton=pcall(require('hotw/clipIK').debugSkeleton,values)
  if not ok then return end
  for _,side in ipairs({'L','R'}) do
    local pose=skeleton[side]
    local color=side=='L' and ColorF(0,.75,1,1) or ColorF(1,.25,.12,1)
    local shoulder,elbow,wrist,target=world(frame,pose.shoulder),world(frame,pose.elbow),world(frame,pose.wrist),world(frame,pose.target)
    if debug.skeleton then
      debugDrawer:drawCylinder(shoulder,elbow,.004,color,false)
      debugDrawer:drawCylinder(elbow,wrist,.003,color,false)
      debugDrawer:drawSphere(shoulder,.011,color,false)
      debugDrawer:drawSphere(elbow,.011,color,false)
      debugDrawer:drawSphere(wrist,.009,color,false)
    end
    if debug.targets then
      debugDrawer:drawSphere(target,.016,ColorF(1,.75,0,1),false)
      debugDrawer:drawLine(wrist,target,ColorF(1,.75,0,1),false)
    end
    if debug.values then
      label(shoulder,side,'shoulder',pose.shoulder,color)
      label(elbow,side,'elbow',pose.elbow,color)
      label(target,side,'target',pose.target,ColorF(1,.75,0,1))
    end
  end
end

return M
