-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
-- Offline capability boundary. Catalog/network/bridge code lives in the addon.
local client,available
local storage=require('hotw/characterStorage')
M.folderInfo=storage.state
M.previewFolder=storage.preview
M.browseFolders=storage.browse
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
local function usesDefaultFolder(addon)
  return addon~=nil and type(addon.canChangeFolder)~='function'
end
function M.downloadLocation()
  return storage.state(usesDefaultFolder(get())).path
end
function M.openFolder()
  local folder=storage.state(usesDefaultFolder(get()))
  local characterDirectory='/'..folder.relative..'/'
  local ok=pcall(function()
    if not FS:directoryExists(characterDirectory)then
      assert(FS:directoryCreate(characterDirectory,true)~=false)
    end
    assert(Engine.Platform.exploreFolder(characterDirectory)~=false)
  end)
  return {success=ok,message=not ok and 'Could not open the characters folder.'or nil}
end
function M.connectionInfo()
  local addon=get()
  if not addon then return missing()end
  local defaultFolder=usesDefaultFolder(addon)
  local cleanupFailed
  if not defaultFolder and storage.needsCleanup() and addon.canChangeFolder() then
    local ok,finished=pcall(storage.finishMove,require('hotw/characters').state().characters)
    cleanupFailed=not ok or not finished
  end
  local info=addon.connectionInfo and addon.connectionInfo()or {success=true}
  local folder=storage.state(defaultFolder)
  info.path,info.relative,info.cacheRisk,info.recommended=folder.path,folder.relative,folder.cacheRisk,folder.recommended
  info.canChangeFolder=not defaultFolder
  info.customFolderUnavailable=defaultFolder and not storage.isLegacy()
  if cleanupFailed and info.success then info.message='Could not finish moving existing characters.' end
  return info
end
function M.changeFolder(value)
  local addon=get()
  if not addon or usesDefaultFolder(addon) then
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
function M.open()local addon=get();return addon and addon.open() or missing()end
function M.copyLink()local addon=get();return addon and addon.copyLink() or missing()end
function M.step()local addon=get();if addon then addon.step()end end
function M.isUpdateRemount(archive)
  if not client or type(archive)~='string' then return false end
  local pending=jsonReadFile('/hotw/hub-addon-update.json')
  if type(pending)~='table' or pending.schema~=1 or pending.archive~=archive or type(pending.version)~='string' then return false end
  local mounted=jsonReadFile('/hotw/hub/addon.json')
  return type(mounted)=='table' and mounted.version==pending.version
end
function M.stop()if client then client.stop();client=nil end;available=nil end
return M
