-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- A character changes only presentation. Vehicle calibration and visibility remain
-- independent of passenger choices.
local M={}
local credits=require('hotw/characterCredits')
local catalog,byId,selected
local path='/settings/hotw/character.json'
local fallback={id='default',name='HOTW Driver',author='1Matzh',nativeReady=true,skeleton='hotw-humanoid-v4',rig='/hotw/humanoid/rig.json',model='/hotw/humanoid/driver.xml',meshes='/hotw/humanoid/fullbody.json',feet='/hotw/humanoid/feet.json',materials='/hotw/humanoid/materials.json',thumbnail='/ui/ui-vue/mods/hotw/assets/characters/default.png'}
local required={'model','meshes','feet','materials','thumbnail'}

local function loadDownloads()
  local root='/hotw/characters/'
  local paths=FS:findFiles(root,'character.json',1,true,false) or {}
  table.sort(paths)
  for _,metadataPath in ipairs(paths) do
    local id=metadataPath:match('^/hotw/characters/([a-z0-9][a-z0-9_%-]*)/character%.json$')
    if id and #id<=40 and not byId[id] then
      local folder=root..id..'/'
      local marker=folder..'hotw-installed.json'
      local managed=FS:fileExists(marker)
      local manifest=managed and jsonReadFile(marker) or nil
      local metadata=jsonReadFile(metadataPath)
      local authors=credits.authors(metadata)
      if not FS:fileExists(folder..'hotw-pending.json') and (not managed or type(manifest)=='table' and manifest.schema==1 and manifest.id==id) and type(metadata)=='table'
        and metadata.id==id and type(metadata.name)=='string' and authors then
        local character={id=id,name=metadata.name,author=metadata.author,authors=authors,downloaded=managed,localCharacter=not managed,
          nativeReady=true,revision=manifest and manifest.revision or metadata.revision,
          model=folder..'fullbody.xml',meshes=folder..'fullbody.json',feet=folder..'feet.json',
          materials=folder..'materials.json',thumbnail=folder..'thumbnail.png',colors=folder..'colors.json'}
        local complete=true
        for _,key in ipairs(required) do
          if not FS:fileExists(character[key]) then complete=false;break end
        end
        local rig=complete and jsonReadFile(character.meshes)
        if complete and type(rig)=='table'and rig.skeletonProfile=='hotw-humanoid-v4'and rig.boneCount==74 then character.skeleton=rig.skeletonProfile;character.rig='/hotw/humanoid/rig.json';catalog[#catalog+1]=character;byId[id]=character end
      end
    end
  end
end

local function load()
  if catalog then return end
  local file=jsonReadFile('/hotw/characters.json')
  catalog,byId={fallback},{default=fallback}
  if type(file)=='table' and file.schema==1 and type(file.characters)=='table' then
    catalog,byId={},{}
    for _,character in ipairs(file.characters) do
      assert(type(character.id)=='string' and character.id:match('^[%w_-]+$') and not byId[character.id],'Invalid character identifier')
      for _,field in ipairs({'name','model','meshes','feet','materials','thumbnail'}) do assert(type(character[field])=='string','Invalid character catalog') end
      character.authors=assert(credits.authors(character),'Invalid character credits')
      catalog[#catalog+1]=character;byId[character.id]=character
    end
    assert(byId.default,'Missing original driver')
  end
  if FS and FS.findFiles then loadDownloads() end
  local saved=jsonReadFile(path)
  selected=type(saved)=='table' and byId[saved.character] and saved.character or 'default'
end
function M.current() load();return byId[selected] end
function M.find(id)load();return byId[id]end
function M.state() load();return {success=true,selected=selected,characters=deepcopy(catalog),hubAvailable=require('hotw/characterHub').available()} end
function M.select(id)
  load()
  if type(id)~='string' or not byId[id] then return {success=false,message='Unknown driver character.'} end
  if id==selected then return M.state() end
  if require('hotw/characterColors').busy() then return {success=false,message='Please wait for the character colors to finish.'} end
  local nextCharacter,old=byId[id],byId[selected]
  for _,field in ipairs(required) do
    if not FS:fileExists(nextCharacter[field]) then return {success=false,message='Missing character asset. Please reinstall Hands on the Wheel.'} end
  end
  local renderer=require('hotw/fullBodyRenderer')
  local saved=jsonReadFile(path)
  local saveAttempted=false
  local ok,err=pcall(function()
    renderer.setCharacter(nextCharacter)
    FS:directoryCreate('/settings/hotw',true)
    saveAttempted=true
    local nextSettings=type(saved)=='table' and deepcopy(saved) or {schema=1}
    nextSettings.character=id
    assert(jsonWriteFile(path,nextSettings,true)~=false,'Could not save driver character.')
    assert((jsonReadFile(path) or {}).character==id,'Could not verify driver character.')
  end)
  if not ok then
    if saveAttempted then
      local savedOk,savedError=pcall(function()
        if saved then assert(jsonWriteFile(path,saved,true)~=false,'Could not restore previous character setting.')
        elseif FS:fileExists(path) then FS:removeFile(path) end
      end)
      if not savedOk then log('E','hotw.characters',tostring(savedError)) end
    end
    local restored,restoreError=pcall(renderer.setCharacter,old)
    if not restored then renderer.clear();log('E','hotw.characters',tostring(restoreError)) end
    return {success=false,message='Could not change character: '..tostring(err)}
  end
  selected=id
  require('hotw/pedalTargets').clear()
  return M.state()
end
function M.refreshDownloads()
  load()
  if require('hotw/characterColors').busy() then return M.state() end
  local previous,previousCatalog=selected,catalog
  catalog,byId,selected=nil,nil,nil
  load()
  local changed=false
  local rebuild=previous~=selected
  for _,old in ipairs(previousCatalog) do
    local current=byId[old.id]
    if (old.downloaded or old.localCharacter) and (not current or old.revision~=current.revision) then
      require('hotw/fullBodyRig').invalidateShape(old.model)
      changed=true
      rebuild=rebuild or old.id==previous
    end
  end
  if changed then require('hotw/passengers').clear() end
  if rebuild then
    require('hotw/fullBodyRenderer').clear()
    require('hotw/pedalTargets').clear()
  end
  return M.state()
end
function M.clearSession() catalog,byId,selected=nil,nil,nil end
return M
