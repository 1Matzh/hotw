-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
local url='https://buymeacoffee.com/1matzh'

-- BeamNG's domain filter rejects this site in openWebBrowser. Use its native
-- clipboard API so players can open the fixed support URL in their browser.
function M.copy()
  local ok,err=pcall(function()
    assert(type(setClipboard)=='function','Clipboard is unavailable.')
    setClipboard(url)
    if type(getClipboard)=='function' then assert(getClipboard()==url,'Clipboard could not be verified.') end
  end)
  if not ok then
    return {success=false,url=url,message='Could not copy the link. Open '..url..' in your browser.'}
  end
  return {success=true,url=url,message='Link copied! Paste it into your browser to support the project.'}
end
return M
