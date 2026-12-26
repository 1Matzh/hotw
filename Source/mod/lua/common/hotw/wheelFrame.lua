-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Contributions to HOTW are allowed under the HOTW Code Use and Contribution License.
-- See LICENSE or the packaged hotw/code-license.txt for the full terms.
-- Driver axes: X left, Y toward the driver, Z up in the wheel plane.
-- Remove authored mesh roll once; then carry that frame with the physical
-- column. Reprojecting against chassis up every frame shakes grips in a cab
-- that pitches/rolls independently of the chassis.
local M={}
function M.rotation(vehicle,neutralRotation,spinAxis,localUp)
  if not spinAxis then return neutralRotation end
  local axis=vec3(spinAxis)
  if axis:squaredLength()<1e-12 then return neutralRotation end
  local normal=(neutralRotation*axis):normalized()
  local forward=vehicle:getDirectionVector()
  if normal:dot(forward)>0 then normal=-normal end
  local up=localUp and neutralRotation*vec3(localUp) or vehicle:getDirectionVectorUp()
  if math.abs(normal:dot(up))>.999 then up=neutralRotation*vec3(0,0,1) end
  return quatFromDir(normal,up)
end
return M
