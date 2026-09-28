-- Native shape import needs a file. Keep only the loaded shape and, during a
-- swap, its replacement. Profiles live elsewhere and are never touched here.
local M={}
local root='/temp/hotw/rig-cache/'
local serial=0
local function owned(path)
  if type(path)~='string' then return false end
  path=path:gsub('\\','/')
  local name=path:match('^/temp/hotw/rig%-cache/(.+)$') or path:match('^/settings/hotw/rig%-cache/(.+)$')
  return name and (name:match('^driver%-%d+%-%d+%.dae$') or name:match('^driver%-%d+%-%d+_actor%.cs$') or name:match('^driver%-%d+%-%d+%.cs$') or name:match('^driver%-%d+%-%d+%.cdae$'))~=nil
end
function M.clean(keep,extra)
  for _,folder in ipairs({root,'/settings/hotw/rig-cache/','/temp/settings/hotw/rig-cache/','/temp/temp/hotw/rig-cache/'}) do
    for _,path in ipairs(FS:findFiles(folder,'*',0,false,false) or {}) do
      path=path:gsub('\\','/')
      local canonical=path:gsub('^/temp/settings/','/settings/'):gsub('^/temp/temp/','/temp/')
      local stem=canonical:gsub('_actor%.cs$','.dae'):gsub('%.cdae$','.dae'):gsub('%.cs$','.dae')
      if owned(canonical) and stem~=keep and stem~=extra then FS:removeFile(path) end
    end
  end
end
function M.write(xml,current)
  serial=serial+1
  local asset=root..'driver-'..tostring(os.time())..'-'..serial..'.dae'
  M.clean(current)
  FS:directoryCreate(root,true)
  assert(writeFile(asset,xml)~=false and readFile(asset)==xml,'Could not prepare the hand preview.')
  return asset
end
M.owned=owned
return M
