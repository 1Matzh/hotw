-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Only private HOTW materials are changed. Textures are generated on demand in
-- bounded replacement sets; no mesh/animation import or per-frame recoloring.
local mathColor=require('hotw/colorMath')
local updateBudgetMs=8

local function readU32(data,index)
  local a,b,c,d=data:byte(index,index+3)
  return a+b*256+c*65536+d*16777216
end

local function rgbRows(bitmap,width,height,scratch)
  -- BeamNG writes bottom-up RGB rows with a 54-byte header, although its
  -- BMP header declares an offset of 56. Accept only this verified layout.
  -- Other layouts and images with alpha use the regular pixel API.
  if bitmap:getBytesPerPixel()~=3 or width%4~=0 then return end
  local saved=bitmap:saveFile(scratch)
  local data=saved and readFile(scratch)
  if FS:fileExists(scratch) then FS:removeFile(scratch) end
  if data and #data==54+width*height*3 and data:sub(1,2)=='BM' and readU32(data,11)==56
     and readU32(data,15)==40 and readU32(data,19)==width and readU32(data,23)==height
     and data:byte(29)==24 and data:byte(30)==0 and readU32(data,31)==0 then return data end
end

local function recolor(bitmap,width,height,transform,rowComplete,scratch)
  local color=ColorI(0,0,0,0)
  local read=bitmap.getColor
  if bitmap.fromBuffer then
    local ffi=require('ffi')
    local size=width*height*4
    local pixels=ffi.new('uint8_t[?]',size)
    local offset=0
    local data=rgbRows(bitmap,width,height,scratch)
    if data then
      local source=ffi.new('uint8_t[?]',#data)
      ffi.copy(source,data,#data)
      data=nil
      coroutine.yield(true)
      for y=0,height-1 do
        local row=54+(height-1-y)*width*3
        for x=row,row+(width-1)*3,3 do
          local r,g,b=transform(source[x],source[x+1],source[x+2])
          pixels[offset],pixels[offset+1],pixels[offset+2],pixels[offset+3]=r,g,b,255
          offset=offset+4
        end
        rowComplete(y)
      end
    else
      for y=0,height-1 do
        for x=0,width-1 do
          if not read(bitmap,x,y,color) then error('Could not read character pixel.') end
          local r,g,b=transform(color.r,color.g,color.b)
          pixels[offset],pixels[offset+1],pixels[offset+2],pixels[offset+3]=r,g,b,color.a
          offset=offset+4
        end
        rowComplete(y)
      end
    end
    local output=GBitmap()
    output:init(width,height,true)
    local buffer=require('string.buffer').new()
    buffer:set(pixels,size)
    assert(output:fromBuffer(buffer),'Could not update character pixels.')
    return output
  end

  local write=bitmap.setColor
  for y=0,height-1 do
    for x=0,width-1 do
      if not read(bitmap,x,y,color) then error('Could not read character pixel.') end
      color.r,color.g,color.b=transform(color.r,color.g,color.b)
      if not write(bitmap,x,y,color) then error('Could not update character pixel.') end
    end
    rowComplete(y)
  end
  return bitmap
end

local function controller(characterId)
local M={}
local path='/settings/hotw/character.json'
local root='/temp/hotw/appearance/'
local attached,entries,applied,maps,job,lastError,lastResult=nil,nil,nil,{},nil,nil,0
local function preferences(id)
  local file=jsonReadFile(path)
  local data=type(file)=='table' and type(file.colors)=='table' and file.colors[id] or {}
  local values={}
  for _,group in ipairs({'clothing','skin'}) do
    local ok,value=pcall(mathColor.validate,type(data)=='table' and data[group])
    values[group]=ok and value or mathColor.original()
  end
  return values
end
local function catalog(id)
  local data=jsonReadFile('/hotw/characterColors.json')
  local entries=data and data.schema==1 and data.characters[id]
  if entries then return entries end
  local character=require('hotw/characters').find(id)
  local entries=character and character.colors and jsonReadFile(character.colors) or {}
  if character and character.directory then
    local storage=require('hotw/characterStorage')
    for _,entry in ipairs(entries)do
      entry.map=storage.resolve(character,entry.map)
      entry.source=storage.resolve(character,entry.source)
    end
  end
  return entries
end
local function material(entry,texture)
  assert(entry.material:match('^hotw_'),'Invalid character material')
  local mat=assert(scenetree.findObject(entry.material),'Character material is unavailable.')
  mat:setField(entry.field or 'diffuseMap',0,texture);mat:reload()
end
local function clean(keep)
  for _,folder in ipairs({root,'/temp'..root}) do
    for _,file in ipairs(FS:findFiles(folder,'*',0,false,false) or {}) do
      -- Check the complete private path, not just the basename returned by
      -- the VFS scan. Never follow nested/traversal paths or foreign results.
      local name=type(file)=='string' and file:sub(1,#folder)==folder and file:sub(#folder+1)
      if name and name:match('^hotw%-color%-(.+)%-%a+%-%d+%-[ch]%-%d+%-%d+%-%d+%.png$')==characterId and not (keep and keep[file]) then FS:removeFile(file) end
    end
  end
end
function M.busy() return job~=nil end
function M.detach()
  job=nil
  for _,entry in ipairs(entries or {}) do pcall(material,entry,entry.map) end
  clean();attached,entries,applied,maps=nil,nil,nil,{};lastError=nil
end
local function save(id,values)
  local exists=FS:fileExists(path)
  local original=exists and assert(readFile(path),'Could not back up character settings')
  local file=exists and jsonReadFile(path) or {schema=1}
  assert(type(file)=='table','Could not read character settings')
  file=deepcopy(file);file.colors=type(file.colors)=='table' and file.colors or {};file.colors[id]=deepcopy(values)
  FS:directoryCreate('/settings/hotw',true)
  local ok,err=pcall(function()
    assert(jsonWriteFile(path,file,true)~=false,'Could not save character colors.')
    local verify=assert(jsonReadFile(path),'Could not verify character colors.')
    for _,group in ipairs({'clothing','skin'}) do
      local value=mathColor.validate(verify.colors and verify.colors[id] and verify.colors[id][group])
      for _,field in ipairs({'hue','strength','lightness','mode'}) do assert(value[field]==values[group][field],'Could not verify character colors.') end
    end
  end)
  if not ok then
    if original then writeFile(path,original) elseif FS:fileExists(path) then FS:removeFile(path) end
    error(err)
  end
end
local function begin(values,groups,persist)
  assert(not job,'Character colors are still being applied.')
  local pending={id=attached,values=values,persist=persist,progress=0,outputs={},targets={},groups=groups}
  local textures,lookup={},{}
  for _,entry in ipairs(entries) do if groups[entry.group] then
    local value=values[entry.group]
    if mathColor.identity(value) then pending.targets[entry.material]=entry.map
    else
      local key=entry.group..'::'..entry.source
      local texture=lookup[key]
      if not texture then
        texture={source=entry.source,group=entry.group,key=key,index=entry.colorIndex}
        textures[#textures+1]=texture;lookup[key]=texture
        -- Names identify the actual color, so the native texture cache never
        -- displays an older image after a filename is reused. Old files are
        -- still removed after publication; names do not accumulate on disk.
        local tag=string.format('%s-%d-%d-%d',value.mode=='hue' and 'h' or 'c',math.floor(value.hue*1000+.5),math.floor(value.strength*1000+.5),math.floor((value.lightness+1)*1000+.5))
        texture.output=root..'hotw-color-'..attached..'-'..entry.group..'-'..texture.index..'-'..tag..'.png'
      end
      pending.targets[entry.material]=texture.output
    end
  end end
  pending.thread=coroutine.create(function()
    FS:directoryCreate(root,true)
    local transforms={}
    for ti,texture in ipairs(textures) do
      local bitmap=GBitmap();assert(bitmap:loadFile(texture.source),'Could not load character color texture.')
      local width,height=bitmap:getWidth(),bitmap:getHeight()
      assert(width>0 and height>0 and width*height<=16777216,'Unsupported character texture size.')
      local transform=transforms[texture.group] or mathColor.prepare(values[texture.group])
      transforms[texture.group]=transform
      coroutine.yield(true)
      bitmap=recolor(bitmap,width,height,transform,function(y)
        pending.progress=((ti-1)+(y+1)/height)/math.max(1,#textures)
        coroutine.yield()
      end,texture.output..'.bmp')
      pending.outputs[texture.output]=true
      assert(bitmap:saveFile(texture.output),'Could not write character color texture.')
      coroutine.yield(true)
    end
    -- Publish only complete textures. Restore every affected material if a
    -- reload or settings save fails, retaining the previous working slots.
    local old=deepcopy(maps)
    local ok,err=pcall(function()
      for _,entry in ipairs(entries) do if pending.targets[entry.material] then material(entry,pending.targets[entry.material]) end end
      if persist then save(attached,values) end
    end)
    if not ok then
      for _,entry in ipairs(entries) do if pending.targets[entry.material] then pcall(material,entry,old[entry.material] or entry.map) end end
      error(err)
    end
    for name,texture in pairs(pending.targets) do maps[name]=texture end
    applied=deepcopy(values)
  end)
  job=pending;lastError=nil
end
function M.attach(character)
  if attached==character.id then
    -- Importing the actor can reload its original materials. Rebind existing
    -- color textures without recreating them or restarting an unfinished job.
    for _,entry in ipairs(entries) do if maps[entry.material] then material(entry,maps[entry.material]) end end
    return
  end
  M.detach();attached=character.id;entries=catalog(attached);applied=preferences(attached)
  local ids,count={},{clothing=0,skin=0}
  for _,entry in ipairs(entries) do
    local key=entry.group..'::'..entry.source
    if not ids[key] then count[entry.group]=count[entry.group]+1;ids[key]=count[entry.group] end
    entry.colorIndex=ids[key]
  end
  local groups={}
  for _,entry in ipairs(entries) do if not mathColor.identity(applied[entry.group]) then groups[entry.group]=true end end
  if next(groups) then begin(deepcopy(applied),groups,false) end
end
function M.state()
  local id=characterId
  local domains={clothing=false,skin=false}
  for _,entry in ipairs(attached==id and entries or catalog(id)) do domains[entry.group]=true end
  return {success=true,character=id,values=attached==id and deepcopy(applied) or preferences(id),available=domains,
    busy=job~=nil,progress=job and job.progress or 1,error=lastError,result=lastResult}
end
function M.apply(group,value,character)
  local ok,err=pcall(function()
    assert(group=='clothing' or group=='skin','Unknown character color group.')
    assert(not job,'Character colors are still being applied.')
    local cleanValue=mathColor.validate(value)
    local available=false;for _,entry in ipairs(attached==character.id and entries or catalog(character.id)) do if entry.group==group then available=true end end
    assert(available,'This character does not have this color group.')
    local initial=attached~=character.id
    if initial then
      loadJsonMaterialsFile(require('hotw/characterStorage').materialFile(character));M.attach(character)
      -- attach only scheduled restoration; no coroutine has run yet. Fold
      -- this first edit into that restoration instead of rejecting Apply.
      job=nil
    end
    local values=deepcopy(applied);values[group]=cleanValue
    local groups={[group]=true}
    if initial then for _,entry in ipairs(entries) do if not mathColor.identity(values[entry.group]) then groups[entry.group]=true end end end
    begin(values,groups,true)
  end)
  if not ok then return {success=false,message=tostring(err)} end
  return M.state()
end
function M.step(budget)
  if not job then return end
  local timer=hptimer();local current=job
  repeat
    local ok,pause=coroutine.resume(current.thread)
    if not ok then
      lastError='Could not apply character colors.';job=nil;lastResult=lastResult+1
      local keep={};for _,p in pairs(maps) do keep[p]=true end;clean(keep)
      log('E','hotw.colors',tostring(pause));return
    end
    if coroutine.status(current.thread)=='dead' then
      job=nil;lastResult=lastResult+1
      local keep={};for _,p in pairs(maps) do keep[p]=true end;clean(keep);return
    end
  until pause or timer:stop()>=budget
end
return M
end

local M={}
local controllers,owners={},{}
local function forCharacter(id)
  if not controllers[id] then controllers[id]=controller(id) end
  return controllers[id]
end
local function selected(player)
  return forCharacter(require('hotw/characters').current(player).id)
end
function M.busy()
  for _,instance in pairs(controllers)do if instance.busy() then return true end end
  return false
end
function M.detach(player)
  player=player or 0
  local id=owners[player]
  if not id then return end
  owners[player]=nil
  for _,other in pairs(owners)do if other==id then return end end
  local instance=controllers[id]
  if instance then instance.detach();controllers[id]=nil end
end
function M.attach(character,player)
  player=player or 0
  if owners[player]~=character.id then M.detach(player);owners[player]=character.id end
  forCharacter(character.id).attach(character)
end
function M.state(player)return selected(player).state()end
function M.apply(group,value,player)
  player=player or 0
  local character=require('hotw/characters').current(player)
  local result=forCharacter(character.id).apply(group,value,character)
  if result.success and owners[player]~=character.id then M.detach(player);owners[player]=character.id end
  return result
end
function M.step()
  local active=0
  for _,instance in pairs(controllers)do if instance.busy() then active=active+1 end end
  if active==0 then return end
  local budget=updateBudgetMs/active
  for _,instance in pairs(controllers)do instance.step(budget) end
end
return M
