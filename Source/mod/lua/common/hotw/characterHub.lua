-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
-- Offline capability boundary. Catalog/network/bridge code lives in the addon.
local client,available
local characterDirectory='/hotw/characters/'
function M.downloadLocation()
  local userPath=FS:getUserPath()
  local separator=userPath:find('\\',1,true)and'\\'or'/'
  return userPath:gsub('[\\/]+$','')..characterDirectory:sub(1,-2):gsub('/',separator)
end
function M.openFolder()
  local ok=pcall(function()
    if not FS:directoryExists(characterDirectory)then
      assert(FS:directoryCreate(characterDirectory,true)~=false)
    end
    assert(Engine.Platform.exploreFolder(characterDirectory)~=false)
  end)
  return {success=ok,message=not ok and 'Could not open the characters folder.'or nil}
end
function M.available()
  if available~=nil then return available end
  if not FS or not FS:fileExists('/hotw/hub/addon.json')or not FS:fileExists('/lua/common/hotw/hubAddon.lua')then available=false;return false end
  local data=jsonReadFile('/hotw/hub/addon.json')
  available=type(data)=='table'and data.schema==1 and data.protocol==1 and data.skeleton=='hotw-humanoid-v4'
  return available
end
local function get()
  if not M.available()then
    if client then client.stop();client=nil end
    return
  end
  if not client then local ok,value=pcall(require,'hotw/hubAddon');if ok then client=value end end
  return client
end
local function missing()return {success=false,addonRequired=true,message='Install the HOTW Hub addon to download more characters.'}end
function M.connectionInfo()
  local addon=get()
  if not addon then return missing()end
  local info=addon.connectionInfo and addon.connectionInfo()or {success=true}
  info.path=M.downloadLocation()
  return info
end
function M.open()local addon=get();return addon and addon.open()or missing()end
function M.copyLink()local addon=get();return addon and addon.copyLink()or missing()end
function M.step()local addon=get();if addon then addon.step()end end
function M.stop()if client then client.stop();client=nil end;available=nil end
return M
