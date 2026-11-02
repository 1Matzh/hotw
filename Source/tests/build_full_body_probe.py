# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Package a native animation capability probe, separate from the released beta."""
from pathlib import Path
import zipfile

root = Path(__file__).resolve().parents[2]
probe = r'''
local M={}
local elapsed,stage=0,0
local report={finished=false}
function M.onUpdate(dt)
  elapsed=elapsed+dt
  local ok,err=pcall(function()
    if stage==0 and elapsed>5 then
      freeroam_freeroam.startFreeroam('/levels/smallgrid/main.level.json')
      stage=1; elapsed=0
    elseif stage==1 and elapsed>45 and be:getPlayerVehicle(0) then
      local state=extensions.hotw.getWheelSettings()
      if not state or not state.available then return end
      local a=require('hotw/animatedActor').create()
      report.methods={}
      for _,name in ipairs({'setNodeTransform','setBoneTransform','getNodeTransform','setThreadPosition'}) do
        report.methods[name]=type(a[name])
      end
      report.slots={}
      for slot=4,9 do
        local success,value=pcall(function()
          local played=a:playThread(slot,'hotw_steer')
          if played then a:setThreadTimeScale(slot,0); a:setThreadPosition(slot,.5) end
          return played
        end)
        report.slots[tostring(slot)]={success=success,value=tostring(value)}
      end
      local vehicle=be:getPlayerVehicle(0)
      local data=core_vehicle_manager.getVehicleData(vehicle:getID()).vdata
      report.refNodes=data.refNodes; report.cameraRefNodes=data.cameraRefNodes
      report.cameraNode=core_camera.getDriverData(vehicle)
      report.cameras=data.cameras
      report.success=true; report.finished=true; stage=2
      jsonWriteFile('/settings/hotw_full_body_test.json',report,true)
    end
  end)
  if not ok then
    report.success=false; report.error=tostring(err); report.finished=true; stage=2
    jsonWriteFile('/settings/hotw_full_body_test.json',report,true)
  end
end
return M
'''
with zipfile.ZipFile(root/'Dist/handsonthewheel-full-body-test.zip','w',zipfile.ZIP_DEFLATED) as z:
    for path in (root/'Source/mod').rglob('*'):
        if path.is_file():
            name=path.relative_to(root/'Source/mod').as_posix()
            data=path.read_bytes()
            if name=='scripts/hotw/modScript.lua':
                data+=b"\nextensions.load('hotwFullBodyTest')\n"
            z.writestr(name,data)
    z.writestr('lua/ge/extensions/hotwFullBodyTest.lua',probe)
print('Built isolated full-body capability probe.')
