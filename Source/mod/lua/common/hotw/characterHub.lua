-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
local folder='/hotw/'
local name='HOTW-Hub.exe'
local repository='https://github.com/1Matzh/hotw-hub'

function M.prepare()
  if Engine.Platform.getOSInfo().type~='windows' then return false end
  local source='/hotw/tools/'..name
  local destination=folder..name
  if FS:fileExists(destination) then return true end
  FS:directoryCreate(folder,true)
  local previous='/hotw/characters/'..name
  if FS:fileExists(previous) and FS:renameFile(previous,destination)==0 then return true end
  if not FS:fileExists(source) then return false end
  local manifest=jsonReadFile('/hotw/tools/hub.json')
  if type(manifest)~='table' or type(manifest.sha256)~='string' or type(manifest.size)~='number' then return false end
  local temporary=destination..'.installing-'..os.time()
  if FS:fileExists(temporary) then return false end
  local copied=FS:copyFile(source,temporary)==0
  local file=copied and io.open(temporary,'rb')
  local bytes=file and file:read('*all')
  if file then file:close() end
  if bytes and #bytes==manifest.size and hashStringSHA256(bytes):lower()==manifest.sha256
      and not FS:fileExists(destination) and FS:renameFile(temporary,destination)==0 then
    return true
  end
  if FS:fileExists(temporary) then FS:removeFile(temporary) end
  return false
end

function M.openFolder()
  local windows=Engine.Platform.getOSInfo().type=='windows'
  local available=windows and M.prepare()
  FS:directoryCreate(folder,true)
  Engine.Platform.exploreFolder(folder)
  if windows and not available then
    return {success=false,message='HOTW Hub is missing. Get the Windows build from GitHub Releases.'}
  end
  return {success=true}
end

function M.copyLink()
  if type(setClipboard)~='function' then return {success=false,message=repository} end
  setClipboard(repository)
  return {success=true,message='GitHub link copied.'}
end

return M
