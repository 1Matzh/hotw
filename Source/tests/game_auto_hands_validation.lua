-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
local result={finished=false,success=false};local elapsed=0
function M.onExtensionLoaded()
 local request=jsonReadFile('/settings/hotw_hand_anchor_request.json');FS:removeFile('/settings/hotw_hand_anchor_request.json')
 if not request or request.expires<os.time()then return end
 local ok,err=pcall(function()
  local state=require('hotw/wheelSettings').state()
  assert(not state.hasSavedConfiguration and not state.hasDefaultConfiguration,'Fixture must omit wheel preset')
  for _,side in ipairs({'L','R'})do for i=1,3 do
   assert(state.values[side].position[i]==0 and state.values[side].rotation[i]==0,'Unknown wheel borrowed another calibration')
  end end
  assert(package.loaded['hotw/handDefaults']==nil,'Automatic hand helper still loaded')
  assert(require('hotw/fullBodyRenderer').isDrawing(),'Native driver missing')
  result.reference=false;result.noGeometryDiscovery=true
 end)
 result.success=ok;result.error=not ok and tostring(err)or nil;result.finished=true
 jsonWriteFile('/settings/hotw_hand_anchor_result.json',result,true)
end
function M.onUpdate(dt)elapsed=elapsed+(dt or 0)end
function M.diagnostics()return deepcopy(result)end
return M
