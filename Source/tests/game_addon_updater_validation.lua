-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
local M={dependencies={'hotw'}}
local started=os.time();local stage=0
local function finish(report)
 report.finished=true;jsonWriteFile('/settings/hotw_auto_update_validation.json',report,true);stage=99
end
function M.onUpdate()
 if stage==99 then return end
 local ok,err=pcall(function()
  if stage==0 and os.time()-started>12 and core_modmanager.isReady()then
   local session=require('hotw/hubBridge').start()
   jsonWriteFile('/settings/hotw_auto_update_session.json',session,true);stage=1
  elseif stage==1 then
   local done=jsonReadFile('/settings/hotw_auto_update_done.json')
   if type(done)=='table'and done.success then
    local updater=require('hotw/hubUpdater');local state=updater.status()
    assert(state.state=='restart'and state.restartRequired,'No restart-required state')
    assert(type(state.version)=='string'and (jsonReadFile('/hotw/hub/addon.json')or{}).version==state.version,'Updated ZIP did not remount')
    finish({success=true,state=state.state,currentVersion=state.currentVersion,installedVersion=state.version,restartRequired=true})
   end
  end
  if os.time()-started>220 then error('Addon update validation timeout')end
 end)
 if not ok then finish({success=false,error=tostring(err)})end
end
return M
