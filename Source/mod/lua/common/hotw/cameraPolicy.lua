local M={}
-- Enhanced Interior Camera's installed cameraModes/enhanceddriver.lua uses
-- this internal name even though its UI events report "driver".
function M.isInterior()
  local name=core_camera.getActiveCamName(0)
  return name=='driver' or name=='enhanceddriver'
end
return M
