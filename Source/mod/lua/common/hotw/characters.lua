-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- A character changes only presentation. Vehicle calibration and visibility remain
-- independent of passenger choices.
local M={}
local catalog,byId,selected
local path='/settings/hotw/character.json'
local fallback={id='default',name='Original Driver',author='Kunos Simulazioni',model='/hotw/rigged/fullbody.dae',meshes='/hotw/rigged/fullbody.json',feet='/hotw/rigged/feet.json',materials='/hotw/fullbody.materials.json',thumbnail='/ui/ui-vue/mods/hotw/assets/characters/default.png'}
local function load()
  if catalog then return end
  local file=jsonReadFile('/hotw/characters.json')
  catalog,byId={fallback},{default=fallback}
  if type(file)=='table' and file.schema==1 and type(file.characters)=='table' then
    catalog,byId={},{}
    for _,character in ipairs(file.characters) do
      assert(type(character.id)=='string' and character.id:match('^[%w_-]+$') and not byId[character.id],'Invalid character identifier')
      for _,field in ipairs({'name','author','model','meshes','feet','materials','thumbnail'}) do assert(type(character[field])=='string','Invalid character catalog') end
      catalog[#catalog+1]=character;byId[character.id]=character
    end
    assert(byId.default,'Missing original driver')
  end
  local saved=jsonReadFile(path)
  selected=type(saved)=='table' and byId[saved.character] and saved.character or 'default'
end
function M.current() load();return byId[selected] end
function M.find(id)load();return byId[id]end
function M.state() load();return {success=true,selected=selected,characters=deepcopy(catalog)} end
function M.select(id)
  load()
  if type(id)~='string' or not byId[id] then return {success=false,message='Unknown driver character.'} end
  if id==selected then return M.state() end
  if require('hotw/characterColors').busy() then return {success=false,message='Please wait for the character colors to finish.'} end
  local nextCharacter,old=byId[id],byId[selected]
  for _,field in ipairs({'model','meshes','feet','materials','thumbnail'}) do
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
function M.clearSession() catalog,byId,selected=nil,nil,nil end
return M
