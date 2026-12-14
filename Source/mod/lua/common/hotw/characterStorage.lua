-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
local legacy='/hotw/characters/'
local recommended='/settings/hotw/characters/'
local preferences='/settings/hotw/character-storage.json'
local selected,prefs
local reserved={art=true,core=true,gameplay=true,hotw=true,levels=true,lua=true,mods=true,scripts=true,shaders=true,ui=true,vehicles=true}
local files={['character.json']=true,['fullbody.xml']=true,['fullbody.json']=true,['feet.json']=true,
  ['materials.json']=true,['colors.json']=true,['thumbnail.png']=true,['hotw-installed.json']=true}

local function normalize(value)
  if type(value)~='string' then return end
  local user=FS:getUserPath():gsub('\\','/'):gsub('/+$','')..'/'
  local path=value:match('^%s*(.-)%s*$'):gsub('\\','/')
  if path:sub(1,#user):lower()==user:lower() then path=path:sub(#user+1)
  elseif path:sub(1,1)=='/' or path:find(':',1,true)then return end
  path=path:gsub('/+$','')
  if path=='' or #path+#user>240 or path:find('[<>:"|?*%c]') or path:find('//',1,true) then return end
  for part in path:gmatch('[^/]+')do
    if part:sub(1,1)==' ' or part:sub(-1):match('[ .]') or part=='.' or part=='..' then return end
    local stem=part:match('^[^.]+')
    if stem and (stem:upper():match('^[CL][OP][MT][1-9]$') or ({CON=true,PRN=true,AUX=true,NUL=true})[stem:upper()]) then return end
  end
  local lower=path:lower()
  local first=lower:match('^[^/]+')
  if (reserved[first] and lower~='hotw/characters') or lower=='settings' or lower=='mods_data' or lower=='temp'
    or lower=='settings/hotw' or lower:find('/.hotw-transactions/',1,true) or lower:sub(-19)=='/.hotw-transactions' then return end
  return '/'..(lower=='hotw/characters' and 'hotw/characters' or path)..'/'
end
function M.root()
  if not selected then
    local saved=jsonReadFile(preferences)
    prefs=type(saved)=='table' and saved.schema==1 and saved or {schema=1}
    selected=normalize(prefs.folder) or legacy
  end
  return selected
end
function M.isLegacy()return M.root()==legacy end
local function details(path)
  local user=FS:getUserPath()
  local separator=user:find('\\',1,true)and'\\'or'/'
  local relative=path:sub(2,-2)
  return {success=true,relative=relative,path=user:gsub('[\\/]+$','')..separator..relative:gsub('/',separator),
    cacheRisk=not relative:lower():match('^settings/'),recommended=recommended:sub(2,-2)}
end
function M.state(useDefault) return details(useDefault and legacy or M.root()) end
function M.preview(value)
  local path=normalize(value)
  return path and details(path) or {success=false,message='Choose a folder inside the BeamNG user folder.'}
end
function M.browse(value)
  if type(value)~='string' then return M.preview(value)end
  -- The three container roots can be browsed, while saving uses a dedicated subfolder.
  local folders={'settings','mods_data','temp'}
  local containers={['']=true,settings=true,mods_data=true,temp=true}
  local root=containers[value] and (value=='' and '/' or '/'..value..'/') or normalize(value)
  if not root then return M.preview(value)end
  local entries,seen={},{}
  local function offer(relative)
    if (containers[relative] or normalize(relative))and not seen[relative]then
      seen[relative]=true
      entries[#entries+1]=relative
    end
  end
  if root=='/'then for _,folder in ipairs(folders)do offer(folder)end end
  for _,entry in ipairs(FS:findFiles(root,'*',0,true,true)or{})do
    local name=entry:sub(1,#root)==root and entry:sub(#root+1):gsub('/$','')
    if name and name~='' and name:sub(1,1)~='.' and not name:find('/',1,true) and FS:directoryExists(root..name) then
      offer(root:sub(2)..name)
    end
  end
  table.sort(entries)
  local relative=root:sub(2):gsub('/$','')
  return {success=true,relative=relative,entries=entries,parent=relative:match('^(.*)/[^/]+$')or'',selectable=normalize(relative)~=nil}
end
function M.transactions()
  local path=M.root()
  return path==legacy and '/hotw/hub-transactions/' or path..'.hotw-transactions/'
end
function M.resolve(character,value)
  if type(value)~='string' or not character.directory then return value end
  local prefix='/hotw/characters/'..character.id..'/'
  return value:sub(1,#prefix)==prefix and character.directory..value:sub(#prefix+1) or value
end
function M.materialFile(character)
  if not character.directory or character.directory==legacy..character.id..'/' then return character.materials end
  local materials=assert(jsonReadFile(character.materials),'Could not read character materials.')
  for _,material in pairs(materials)do
    for _,stage in ipairs(material.Stages or {})do
      for key,value in pairs(stage)do if key:match('Map$')then stage[key]=M.resolve(character,value) end end
    end
  end
  local folder='/temp/hotw/character-materials/'
  local file=folder..character.id..'.materials.json'
  assert(FS:directoryCreate(folder,true)~=false and jsonWriteFile(file,materials,true)~=false,'Could not read character materials.')
  return file
end
local function isCharacterFile(name)
  return files[name] or name:match('^textures/[%w_.%-]+%.png$') or name:match('^textures/[%w_.%-]+%.dds$')
    or name:match('^pbr/[%w_.%-]+%.png$') or name:match('^pbr/[%w_.%-]+%.dds$')
end
local function requireSuccess(success,message)
  if not success then error(message,0)end
end
local function characterFiles(folder)
  local result={}
  for _,path in ipairs(FS:findFiles(folder,'*',-1,true,false)or {})do
    local name=path:sub(1,#folder)==folder and path:sub(#folder+1)
    if name and not name:find('..',1,true) and isCharacterFile(name) then result[#result+1]=name end
  end
  return result
end
local function filesMatch(from,target,names)
  for _,name in ipairs(names)do
    if FS.getFileRealPath then
      local a,b=FS:getFileRealPath(from..name),FS:getFileRealPath(target..name)
      if type(a)=='string' and type(b)=='string' and a~='' and a:lower()==b:lower() then return false end
    end
    local original=readFile(from..name)
    if original==nil or original~=readFile(target..name) then return false end
  end
  return true
end
local function removeEmpty(folder)
  if FS:directoryExists(folder) and #(FS:findFiles(folder,'*',0,true,true)or{})==0 then FS:directoryRemove(folder)end
end
local function retire(from,target)
  local names=characterFiles(from)
  if not filesMatch(from,target,names) then return false end
  for _,name in ipairs(names)do
    FS:removeFile(from..name)
    if FS:fileExists(from..name) then return false end
  end
  removeEmpty(from..'textures/')
  removeEmpty(from..'pbr/')
  removeEmpty(from)
  return true
end
local function savePreferences(value)
  requireSuccess(FS:directoryCreate('/settings/hotw',true)~=false and
    jsonWriteFile(preferences,value,true)~=false,'Could not save the characters folder.')
  local stored=jsonReadFile(preferences)
  requireSuccess(type(stored)=='table' and stored.folder==value.folder and
    stored.legacyScanned==value.legacyScanned and
    (stored.pending==nil)==(value.pending==nil),'Could not save the characters folder.')
  prefs=value
end
local function planCopy(character,destination)
  local from=character.directory
  local target=destination..character.id..'/'
  local pending=target..'hotw-pending.json'
  local names=characterFiles(from)
  local exists=FS:directoryExists(target)
  if exists then
    local marker=FS:fileExists(pending)and jsonReadFile(pending)
    if type(marker)~='table' or marker.storageCopy~=from then
      requireSuccess(not FS:fileExists(pending) and filesMatch(from,target,names),
        'The destination already contains a different copy of a character.')
      return
    end
  end
  return {from=from,target=target,pending=pending,names=names,exists=exists,id=character.id}
end
local function copyCharacter(copy)
  local from,target,pending=copy.from,copy.target,copy.pending
  if not copy.exists then
    requireSuccess(FS:directoryCreate(target,true)~=false,'Could not copy existing characters.')
    requireSuccess(jsonWriteFile(pending,{schema=1,id=copy.id,storageCopy=from},true)~=false,'Could not copy existing characters.')
  end
  for _,name in ipairs(copy.names)do
    local sub=name:match('^([^/]+)/')
    if sub then requireSuccess(FS:directoryCreate(target..sub,true)~=false,'Could not copy existing characters.') end
    requireSuccess(FS:copyFile(from..name,target..name)==0,'Could not copy existing characters.')
  end
  requireSuccess(filesMatch(from,target,copy.names),'Could not copy existing characters.')
  requireSuccess(FS:removeFile(pending)~=false,'Could not copy existing characters.')
end
local function safeId(id)
  return type(id)=='string' and #id<=40 and id~='default' and id:match('^[a-z0-9][a-z0-9_%-]*$')
end
function M.finishMove(characters)
  local destination=M.root()
  local pending=type(prefs.pending)=='table'and prefs.pending
  local from=pending and normalize(pending.folder)
  if from and from:lower()~=destination:lower() and type(pending.ids)=='table' then
    for _,id in ipairs(pending.ids)do
      if safeId(id) and not retire(from..id..'/',destination..id..'/') then return false end
    end
    removeEmpty(from)
  end
  -- Retire byte-identical legacy duplicates left by the first folder picker.
  if destination~=legacy and not prefs.legacyScanned then
    for _,character in ipairs(characters)do
      local id=character.id
      if character.directory==destination..id..'/' and safeId(id)
        and FS:fileExists(legacy..id..'/character.json') and not FS:fileExists(legacy..id..'/hotw-pending.json') then
        local old=legacy..id..'/'
        if filesMatch(old,character.directory,characterFiles(old)) then
          if not retire(old,character.directory) then return false end
        end
      end
    end
    removeEmpty(legacy)
    savePreferences({schema=1,folder=prefs.folder,legacyScanned=true})
  elseif pending then
    savePreferences({schema=1,folder=prefs.folder,legacyScanned=prefs.legacyScanned})
  end
  return true
end
function M.needsCleanup()
  return M.root()~=legacy and not prefs.legacyScanned or prefs.pending~=nil
end
function M.save(value,characters)
  local path=normalize(value)
  if not path then return M.preview(value)end
  local current=M.root()
  local settled,complete=pcall(M.finishMove,characters)
  if not settled or not complete then return {success=false,message='Could not finish moving existing characters.'}end
  if path:lower()==current:lower() then return details(current)end
  if path:lower():sub(1,#current)==current:lower() or current:lower():sub(1,#path)==path:lower()then
    return {success=false,message='Choose a folder separate from the current characters folder.'}
  end
  local ok,err=pcall(function()
    requireSuccess(FS:directoryCreate(path,true)~=false,'Could not create the characters folder.')
    local ids,copies={},{}
    for _,character in ipairs(characters)do
      if safeId(character.id) and character.directory==current..character.id..'/' then
        local copy=planCopy(character,path)
        if copy then copies[#copies+1]=copy end
        ids[#ids+1]=character.id
      end
    end
    for _,copy in ipairs(copies)do copyCharacter(copy)end
    savePreferences({schema=1,folder=path:sub(2,-2),legacyScanned=prefs.legacyScanned,
      pending={folder=current:sub(2,-2),ids=ids}})
  end)
  if not ok then return {success=false,message=tostring(err)}end
  selected=path
  local finished,clean=pcall(M.finishMove,characters)
  local result=details(path)
  if not finished or not clean then result.message='Could not finish moving existing characters.' end
  return result
end
return M
