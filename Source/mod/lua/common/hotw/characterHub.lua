-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
-- Offline capability boundary. Catalog/network/bridge code lives in the addon.
local client,available
local storage=require('hotw/characterStorage')
function M.downloadLocation()
  return storage.state().path
end
M.folderInfo=storage.state
M.previewFolder=storage.preview
M.browseFolders=storage.browse
function M.openFolder()
  local characterDirectory=storage.root()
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
local function canConnect(addon)
  if not addon then return false,missing()end
  if not storage.isLegacy() and not addon.canChangeFolder then
    return false,{success=false,message='Update HOTW Hub to use the selected characters folder.'}
  end
  return true
end
function M.connectionInfo()
  local addon=get()
  local ready,failure=canConnect(addon)
  if not ready then return failure end
  local cleanupFailed
  if storage.needsCleanup() and addon.canChangeFolder and addon.canChangeFolder() then
    local ok,finished=pcall(storage.finishMove,require('hotw/characters').state().characters)
    cleanupFailed=not ok or not finished
  end
  local info=addon.connectionInfo and addon.connectionInfo()or {success=true}
  local folder=storage.state()
  info.path,info.relative,info.cacheRisk,info.recommended=folder.path,folder.relative,folder.cacheRisk,folder.recommended
  info.canChangeFolder=type(addon.canChangeFolder)=='function'
  if cleanupFailed and info.success then info.message='Could not finish moving existing characters.' end
  return info
end
function M.changeFolder(value)
  local addon=get()
  if not addon or not addon.canChangeFolder then
    return {success=false,message='Update HOTW Hub to change the characters folder.'}
  end
  if not addon.canChangeFolder() then return {success=false,message='Finish the current HOTW Hub operation before changing folders.'}end
  if require('hotw/characterColors').busy()then return {success=false,message='Please wait for the character colors to finish.'}end
  local characters=require('hotw/characters')
  local before=storage.root()
  local result=storage.save(value,characters.state().characters)
  if result.success and storage.root()~=before then
    addon.stop()
    characters.refreshDownloads()
    guihooks.trigger('HotwCharactersChanged')
  end
  return result
end
function M.open()local addon=get();local ready,failure=canConnect(addon);return ready and addon.open() or failure end
function M.copyLink()local addon=get();local ready,failure=canConnect(addon);return ready and addon.copyLink() or failure end
function M.step()local addon=get();if addon then addon.step()end end
function M.stop()if client then client.stop();client=nil end;available=nil end
return M
