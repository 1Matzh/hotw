-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
function M.onExtensionLoaded()
 local r={success=true,finished=true,api={}}
 for k,v in pairs(TorqueScript)do r.api[k]=type(v)end
 jsonWriteFile('/settings/hotw_tab_navigation_result.json',r,true)
end
return M
