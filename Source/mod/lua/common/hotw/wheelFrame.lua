-- Driver axes: X left, Y toward the driver, Z up in the wheel plane.
-- The neutral prop follows cabin deformation; vehicle up removes mesh roll.
local M={}
function M.rotation(vehicle,neutralRotation,spinAxis)
  if not spinAxis then return neutralRotation end
  local axis=vec3(spinAxis)
  if axis:squaredLength()<1e-12 then return neutralRotation end
  local normal=(neutralRotation*axis):normalized()
  local forward=vehicle:getDirectionVector()
  if normal:dot(forward)>0 then normal=-normal end
  local up=vehicle:getDirectionVectorUp()
  if math.abs(normal:dot(up))>.999 then up=neutralRotation*vec3(0,0,1) end
  return quatFromDir(normal,up)
end
return M
