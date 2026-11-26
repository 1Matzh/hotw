-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local function newInstance(require,player)
local M={}
local activeKey,mode
function M.hide() activeKey=nil end
function M.worldAxis(axis)
  local f=assert(require('hotw/animatedActor').getFrame(),'The driver rig is not ready.')
  local v={0,0,0}; v[axis]=1
  local localAxis=f.rotation:inversed()*vec3(v)
  return {localAxis.x,localAxis.y,localAxis.z}
end
local function plus(a,b) return {a[1]+b[1],a[2]+b[2],a[3]+b[3]} end
function M.project(aspect,displayMode)
  local state=require('hotw/wheelSettings').state()
  local f=require('hotw/animatedActor').getFrame()
  if not state.available or not f then return {available=false} end
  activeKey=state.key; mode=displayMode=='rotation' and 'rotation' or 'position'
  local view=core_camera.getContextIdForPlayer and core_camera.getContextIdForPlayer(player)
  local camera=vec3(core_camera.getPosition(view)); local q=quat(core_camera.getQuat(view))
  local right,forward,up=q*vec3(1,0,0),q*vec3(0,1,0),q*vec3(0,0,1)
  local tangent=math.tan(core_camera.getFovRad(view)/2)
  aspect=tonumber(aspect) or 1.77; if aspect<.2 or aspect>10 then aspect=1.77 end
  local function screen(p)
    local delta=vec3(p)-camera
    local z=delta:dot(forward); if z<.01 then return nil end
    return {(1+delta:dot(right)/(z*tangent*aspect))*.5,(1-delta:dot(up)/(z*tangent))*.5}
  end
  local neutral=require('hotw/clipIK').neutralHands()
  local result={available=true,key=state.key,hands={}}
  for _,side in ipairs({'L','R'}) do
    local p=plus(neutral[side],state.values[side].position)
    local world=f.origin+f.rotation*vec3(p); p={world.x,world.y,world.z}
    local hand={center=screen(p),axes={},rings={}}
    for axis=1,3 do
      local tip={unpack(p)}; tip[axis]=tip[axis]+.075
      hand.axes[axis]=screen(tip)
      local ring={}; local a,b=axis%3+1,(axis+1)%3+1
      for n=0,48 do
        local point={unpack(p)}; local t=n*math.pi*2/48
        point[a]=point[a]+.05*math.cos(t); point[b]=point[b]+.05*math.sin(t)
        ring[#ring+1]=screen(point)
      end
      hand.rings[axis]=ring
    end
    if hand.center then result.hands[side]=hand end
  end
  return result
end
function M.draw()
  if not activeKey then return end
  local state=require('hotw/wheelSettings').state()
  local f=require('hotw/animatedActor').getFrame()
  if not state.available or state.key~=activeKey or not f then M.hide(); return end
  local neutral=require('hotw/clipIK').neutralHands()
  local colors={ColorF(1,.22,.28,1),ColorF(.12,.9,.4,1),ColorF(.1,.5,1,1)}
  local function world(p) return vec3(p) end
  for _,side in ipairs({'L','R'}) do
    local p=plus(neutral[side],state.values[side].position)
    local absolute=f.origin+f.rotation*vec3(p); p={absolute.x,absolute.y,absolute.z}
    local center=world(p)
    debugDrawer:drawSphere(center,.0035,ColorF(1,1,1,1),false)
    for axis=1,3 do
      if mode=='position' then
        local tip={unpack(p)}; tip[axis]=tip[axis]+.063
        debugDrawer:drawCylinder(center,world(tip),.0013,colors[axis],false)
        -- Tapered arrowhead, drawn as native world-space solids.
        for step=0,5 do
          local a,b={unpack(p)},{unpack(p)}
          a[axis]=a[axis]+.063+step*.002; b[axis]=b[axis]+.065+step*.002
          debugDrawer:drawCylinder(world(a),world(b),.0055*(6-step)/6,colors[axis],false)
        end
      else
        local a,b=axis%3+1,(axis+1)%3+1
        local previous
        for n=0,48 do
          local point={unpack(p)}; local t=n*math.pi*2/48
          point[a]=point[a]+.05*math.cos(t); point[b]=point[b]+.05*math.sin(t)
          local current=world(point)
          if previous then debugDrawer:drawCylinder(previous,current,.0012,colors[axis],false) end
          previous=current
        end
      end
    end
  end
end
return M
end
local instance=newInstance(require,0)
instance.newInstance=newInstance
return instance
