-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Contributions to HOTW are allowed under the HOTW Code Use and Contribution License.
-- See LICENSE or the packaged hotw/code-license.txt for the full terms.
local M={}
function M.onExtensionLoaded()
 local r={success=true,finished=true,api={}}
 for k,v in pairs(TorqueScript)do r.api[k]=type(v)end
 jsonWriteFile('/settings/hotw_tab_navigation_result.json',r,true)
end
return M
