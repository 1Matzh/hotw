-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Temporary close-up cameras, owned by one editor lease and restored on close.
local M={}
local active,saved,profiles
local views={
  front={offset={0,.55,0},up={0,0,1},fov=50},
  side={offset={-.55,0,0},up={0,0,1},fov=50},
  top={offset={0,0,.45},up={0,-1,0},fov=55}
}

function M.stop(restore)
  local previous=active
  active=nil
  local snapshot=saved
  saved=nil
  if restore and previous and snapshot and core_camera.getActiveCamName(0)=='free' then
    local vehicle=be:getPlayerVehicle(0)
    if vehicle and vehicle:getID()==previous.vehicleId and not (gameplay_walk and gameplay_walk.isWalking()) then
      core_camera.setContextCameraState('main',snapshot)
    end
  end
end

function M.update()
  if not active then return end
  local current,wheel,data,vehicle=require('hotw/wheelSettings').resolve()
  if not current or current.key~=active.key or current.vehicleId~=active.vehicleId then M.stop(false); return end
  -- Respect a camera selected by the user instead of forcing the editor view back.
  if core_camera.getActiveCamName(0)~='free' then M.stop(false); return end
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
  core_camera.setPosition(0,target+offset)
  core_camera.setRotation(vehicle:getID(),quatFromDir(-offset,rotation*vec3(spec.up)))
  core_camera.setFOV(vehicle:getID(),spec.fov)
end

function M.start(id,key,vehicleId,view)
  assert(views[view],'Invalid adjustment view.')
  if active and active.id~=id then M.stop(true) end
  if not active then saved=core_camera.getContextCameraState('main') end
  active={id=id,key=key,vehicleId=vehicleId,view=view}
  core_camera.setByName(0,'free',false)
  M.update()
end

return M
