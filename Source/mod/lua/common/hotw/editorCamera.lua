-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Temporary close-up cameras, owned by one editor lease and restored on close.
local function newInstance(require,player)
local M={}
local active,saved,profiles
local views={
  front={offset={0,.55,0},up={0,0,1},fov=50},
  side={offset={-.55,0,0},up={0,0,1},fov=50},
  top={offset={0,0,.45},up={0,-1,0},fov=55}
}
local function contextId()
  return (core_camera.getContextIdForPlayer and core_camera.getContextIdForPlayer(player)) or 'main'
end

function M.stop(restore)
  local previous=active
  active=nil
  local snapshot=saved
  saved=nil
  if restore and previous and snapshot and contextId()==previous.context and core_camera.getActiveCamName(player)=='free' then
    local vehicle=be:getPlayerVehicle(player)
    if vehicle and vehicle:getID()==previous.vehicleId and not (gameplay_walk and gameplay_walk.isWalking(player)) then
      if core_camera.setContextCameraState then
        core_camera.setContextCameraState(previous.context,snapshot)
      elseif snapshot.cam and core_camera.setByName then
        core_camera.setByName(player,snapshot.cam,false)
        if snapshot.cam=='free' and snapshot.pos and snapshot.rot then
          core_camera.setPosRot(vehicle:getID(),snapshot.pos.x,snapshot.pos.y,snapshot.pos.z,snapshot.rot.x,snapshot.rot.y,snapshot.rot.z,snapshot.rot.w)
          if snapshot.fov and core_camera.setFOV then core_camera.setFOV(vehicle:getID(),snapshot.fov) end
        end
      end
    end
  end
end

function M.update()
  if not active then return end
  local current,wheel,data,vehicle=require('hotw/wheelSettings').resolve()
  if not current or current.key~=active.key or current.vehicleId~=active.vehicleId then M.stop(false); return end
  -- Respect a camera selected by the user instead of forcing the editor view back.
  if contextId()~=active.context or core_camera.getActiveCamName(player)~='free' then M.stop(false); return end
  local neutral
  for _,p in pairs(data.props or {}) do
    if (p.originalMesh or p.mesh)=='hotw_arms_prop' and not p.hotwReplaySignal and not p.hotwHornSignal and not p.hotwHandbrakeSignal then neutral=p; break end
  end
  local prop=neutral and vehicle:getProp(neutral.pid)
  if not prop then return end -- wait for a vehicle reset to finish binding props
  local matrix=prop:getLiveTransformWorld()
  local rotation=require('hotw/wheelFrame').rotation(vehicle,quat(matrix:toQuatF()),neutral.hotwSteeringAxis,neutral.hotwWheelUpLocal)
  profiles=profiles or jsonReadFile('/hotw/profiles.json') or {}
  local profile=profiles[current.mesh] or {}
  local center=vec3(profile.center_m or {0,0,0})
  local target=matrix:getColumn(3)+vehicle:getPosition()+quat(matrix:toQuatF())*center
  local spec=views[active.view]
  local offset=rotation*vec3(spec.offset)
  local pos,rot=target+offset,quatFromDir(-offset,rotation*vec3(spec.up))
  if active.context=='main' then
    core_camera.setPosition(player,pos)
    core_camera.setRotation(vehicle:getID(),rot)
    core_camera.setFOV(vehicle:getID(),spec.fov)
  else
    core_camera.setContextCameraState(active.context,{cam='free',pos=pos,rot=rot,fov=spec.fov})
  end
end

function M.start(id,key,vehicleId,view)
  assert(views[view],'Invalid adjustment view.')
  if active and active.id~=id then M.stop(true) end
  local context=contextId()
  assert(player==0 or context~='main','No split-screen view is available for this player.')
  if not active then
    if core_camera.getContextCameraState then
      saved=core_camera.getContextCameraState(context)
    else
      saved={
        cam=core_camera.getActiveCamName and core_camera.getActiveCamName(player) or 'orbit',
        pos=core_camera.getPosition and core_camera.getPosition(),
        rot=core_camera.getQuat and core_camera.getQuat(),
        fov=core_camera.getFovDeg and core_camera.getFovDeg()
      }
    end
  end
  active={id=id,key=key,vehicleId=vehicleId,view=view,context=context}
  if context=='main' then core_camera.setByName(player,'free',false)
  else core_camera.setContextCamera(context,'free',false) end
  M.update()
end

return M
end
local instance=newInstance(require,0)
instance.newInstance=newInstance
return instance
