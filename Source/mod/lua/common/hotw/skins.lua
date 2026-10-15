-- A skin changes only presentation. Vehicle calibration and visibility remain
-- independent, and only one full-body actor exists at a time.
local M={}
local catalog,byId,selected
local path='/settings/hotw/skin.json'
local fallback={id='default',name='Original Driver',author='Kunos Simulazioni',model='/hotw/rigged/fullbody.dae',meshes='/hotw/rigged/fullbody.json',feet='/hotw/rigged/feet.json',materials='/hotw/fullbody.materials.json',thumbnail='/ui/ui-vue/mods/hotw/assets/skins/default.png'}
local function load()
  if catalog then return end
  local file=jsonReadFile('/hotw/skins.json')
  catalog,byId={fallback},{default=fallback}
  if type(file)=='table' and file.schema==1 and type(file.skins)=='table' then
    catalog,byId={},{}
    for _,skin in ipairs(file.skins) do
      assert(type(skin.id)=='string' and skin.id:match('^[%w_-]+$') and not byId[skin.id],'Invalid skin identifier')
      for _,field in ipairs({'name','author','model','meshes','feet','materials','thumbnail'}) do assert(type(skin[field])=='string','Invalid character catalog') end
      catalog[#catalog+1]=skin;byId[skin.id]=skin
    end
    assert(byId.default,'Missing original driver')
  end
  local saved=jsonReadFile(path)
  selected=type(saved)=='table' and byId[saved.skin] and saved.skin or 'default'
end
function M.current() load();return byId[selected] end
function M.state() load();return {success=true,selected=selected,skins=deepcopy(catalog)} end
function M.select(id)
  load()
  if type(id)~='string' or not byId[id] then return {success=false,message='Unknown driver character.'} end
  if id==selected then return M.state() end
  local nextSkin,old=byId[id],byId[selected]
  for _,field in ipairs({'model','meshes','feet','materials','thumbnail'}) do
    if not FS:fileExists(nextSkin[field]) then return {success=false,message='Missing character asset. Please reinstall Hands on the Wheel.'} end
  end
  local renderer=require('hotw/fullBodyRenderer')
  local saved=jsonReadFile(path)
  local saveAttempted=false
  local ok,err=pcall(function()
    renderer.setSkin(nextSkin)
    FS:directoryCreate('/settings/hotw',true)
    saveAttempted=true
    assert(jsonWriteFile(path,{schema=1,skin=id},true)~=false,'Could not save driver skin.')
    assert((jsonReadFile(path) or {}).skin==id,'Could not verify driver skin.')
  end)
  if not ok then
    if saveAttempted then
      local savedOk,savedError=pcall(function()
        if saved then assert(jsonWriteFile(path,saved,true)~=false,'Could not restore previous skin setting.')
        elseif FS:fileExists(path) then FS:removeFile(path) end
      end)
      if not savedOk then log('E','hotw.skins',tostring(savedError)) end
    end
    local restored,restoreError=pcall(renderer.setSkin,old)
    if not restored then renderer.clear();log('E','hotw.skins',tostring(restoreError)) end
    return {success=false,message='Could not change character: '..tostring(err)}
  end
  selected=id
  require('hotw/pedalTargets').clear()
  return M.state()
end
function M.clearSession() catalog,byId,selected=nil,nil,nil end
return M
