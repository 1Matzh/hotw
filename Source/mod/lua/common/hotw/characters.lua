-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- A character changes only presentation. Vehicle calibration and visibility remain
-- independent of passenger choices.
local M={}
local credits=require('hotw/characterCredits')
local storage=require('hotw/characterStorage')
local catalog,byId,selected,splitCharacters
local path='/settings/hotw/character.json'
local fallback={id='default',name='HOTW Driver',author='1Matzh',nativeReady=true,skeleton='hotw-humanoid-v4',rig='/hotw/humanoid/rig.json',model='/hotw/humanoid/driver.xml',meshes='/hotw/humanoid/fullbody.json',feet='/hotw/humanoid/feet.json',materials='/hotw/humanoid/materials.json',thumbnail='/ui/ui-vue/mods/hotw/assets/characters/default.png'}
local required={'model','meshes','feet','materials','thumbnail'}

local function loadDownloads()
  local root=storage.root()
  local paths=FS:findFiles(root,'character.json',1,true,false) or {}
  table.sort(paths)
  for _,metadataPath in ipairs(paths) do
    local id=metadataPath:sub(1,#root)==root and metadataPath:sub(#root+1):match('^([a-z0-9][a-z0-9_%-]*)/character%.json$')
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
          nativeReady=true,directory=folder,revision=manifest and manifest.revision or metadata.revision,
          model=folder..'fullbody.xml',meshes=folder..'fullbody.json',feet=folder..'feet.json',
          materials=folder..'materials.json',thumbnail=folder..'thumbnail.png',colors=folder..'colors.json'}
        local complete=true
        for _,key in ipairs(required) do
          if not FS:fileExists(character[key]) then complete=false;break end
        end
        local rig=complete and jsonReadFile(character.meshes)
        if type(rig)=='table' then
          if rig.skeletonProfile=='hotw-humanoid-v4' and rig.boneCount==74 then
            character.rig='/hotw/humanoid/rig.json'
          elseif rig.skeletonProfile=='hotw-motion-original-skin' and rig.boneCount==57 and rig.originalSkin==true then
            character.originalSkin=true
            character.rig='/hotw/motion/skeleton.json'
          end
          if character.rig then
            character.skeleton=rig.skeletonProfile
            catalog[#catalog+1]=character
            byId[id]=character
          end
        end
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
  splitCharacters=type(saved)=='table' and type(saved.splitCharacters)=='table' and saved.splitCharacters or {}
end
local function selection(player)
  if player and player~=0 then
    local id=splitCharacters[tostring(player)]
    return byId[id] and id or 'default'
  end
  return selected
end
function M.current(player) load();return byId[selection(player)] end
function M.find(id)load();return byId[id]end
function M.state()
  load()
  local players=require('hotw/splitScreenDrivers').participants()
  if players then for _,entry in ipairs(players)do entry.character=selection(entry.player) end end
  return {success=true,selected=selected,players=players,characters=deepcopy(catalog),hubAvailable=require('hotw/characterHub').available()}
end
function M.select(id,player)
  load()
  if type(id)~='string' or not byId[id] then return {success=false,message='Unknown driver character.'} end
  player=player or 0
  local split=require('hotw/splitScreenDrivers')
  if player~=0 then
    local available=false
    for _,active in ipairs(split.players() or {})do if active==player then available=true;break end end
    if not available then return {success=false,message='This player is no longer in split screen.'} end
  end
  if id==selection(player) then return M.state() end
  if require('hotw/characterColors').busy() then return {success=false,message='Please wait for the character colors to finish.'} end
  local nextCharacter,old=byId[id],byId[selection(player)]
  for _,field in ipairs(required) do
    if not FS:fileExists(nextCharacter[field]) then return {success=false,message='Missing character asset. Please reinstall Hands on the Wheel.'} end
  end
  local renderer
  if player==0 then renderer=require('hotw/fullBodyRenderer')
  else renderer=split.body(player) end
  local saved=jsonReadFile(path)
  local saveAttempted=false
  local field=tostring(player)
  local function savedSelection(data)
    if player==0 then return data.character end
    return type(data.splitCharacters)=='table' and data.splitCharacters[field]
  end
  local ok,err=pcall(function()
    if renderer then renderer.setCharacter(nextCharacter) end
    FS:directoryCreate('/settings/hotw',true)
    saveAttempted=true
    local nextSettings=type(saved)=='table' and deepcopy(saved) or {schema=1}
    if player==0 then nextSettings.character=id
    else
      nextSettings.splitCharacters=type(nextSettings.splitCharacters)=='table' and nextSettings.splitCharacters or {}
      nextSettings.splitCharacters[field]=id
    end
    assert(jsonWriteFile(path,nextSettings,true)~=false,'Could not save driver character.')
    assert(savedSelection(jsonReadFile(path) or {})==id,'Could not verify driver character.')
  end)
  if not ok then
    if saveAttempted then
      local savedOk,savedError=pcall(function()
        if saved then assert(jsonWriteFile(path,saved,true)~=false,'Could not restore previous character setting.')
        elseif FS:fileExists(path) then FS:removeFile(path) end
      end)
      if not savedOk then log('E','hotw.characters',tostring(savedError)) end
    end
    if renderer then
      local restored,restoreError=pcall(renderer.setCharacter,old)
      if not restored then renderer.clear();log('E','hotw.characters',tostring(restoreError)) end
    end
    return {success=false,message='Could not change character: '..tostring(err)}
  end
  if player==0 then
    selected=id
    require('hotw/pedalTargets').clear()
  else splitCharacters[field]=id end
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
    if (old.downloaded or old.localCharacter) and (not current or old.model~=current.model or old.revision~=current.revision) then
      require('hotw/fullBodyRig').invalidateShape(old.model)
      changed=true
      rebuild=rebuild or old.id==previous
    end
  end
  if changed then require('hotw/passengers').clear();require('hotw/splitScreenDrivers').clear() end
  if rebuild then
    require('hotw/fullBodyRenderer').clear()
    require('hotw/pedalTargets').clear()
  end
  return M.state()
end
function M.clearSession() catalog,byId,selected,splitCharacters=nil,nil,nil,nil end
return M
