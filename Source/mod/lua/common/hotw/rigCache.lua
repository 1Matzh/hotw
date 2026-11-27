-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-- Native shape import needs a file. Keep only the loaded shape and, during a
-- swap, its replacement. Profiles live elsewhere and are never touched here.
local function newInstance(require,player)
local M={}
local splitRoot='/temp/hotw/splitscreen/'
local base=player==0 and '/temp/hotw/' or splitRoot..'player-'..player..'/'
local root=base..'rig-cache/'
local serial=0
local groups={
  rig={root=root,prefix='driver',suffixes={'.dae','.cdae','.cs','_actor.cs','.dae.asset.json','.cdae.asset.json','.cs.dso','_actor.cs.dso'}},
  passengers={root=base..'passengers/',prefix='passenger',suffixes={'.dae','.cdae','.cs','_actor.cs','_pose.cs','_inspect.cs','.dae.asset.json','.cdae.asset.json','.cs.dso','_actor.cs.dso','_pose.cs.dso','_inspect.cs.dso'}},
  body={root=base..'full-body/',prefix='body',suffixes={'.dae','.cdae','.cs','_actor.cs','_pose.cs','_inspect.cs','.dae.asset.json','.cdae.asset.json','.cs.dso','_actor.cs.dso','_pose.cs.dso','_inspect.cs.dso'}},
  pedals={root=base..'pedals/',prefix='probe',suffixes={'.dae','.cdae','.cs','_copy.cs','_source.dae','_source.cdae','_source.cs','.dae.asset.json','.cdae.asset.json','_source.dae.asset.json','_source.cdae.asset.json','.cs.dso','_copy.cs.dso','_source.cs.dso'}}
}
for _,rule in pairs(groups) do
  for _,suffix in ipairs({'_native.cdae','_native.cs','_native.cs.dso','_native.cdae.asset.json','_materials.json'}) do rule.suffixes[#rule.suffixes+1]=suffix end
end
local function canonical(path)
  if type(path)~='string' then return '' end
  path=path:gsub('\\','/')
  if path:sub(1,1)~='/' then path='/'..path end
  return path:gsub('^/temp/settings/','/settings/'):gsub('^/temp/temp/','/temp/')
end
local function stemIn(path,rule,folder)
  if path:sub(1,#folder)~=folder then return end
  local name=path:sub(#folder+1)
  local base,suffix=name:match('^('..rule.prefix..'%-%d+%-%d+)(.+)$')
  if not base then return end
  for _,allowed in ipairs(rule.suffixes) do if suffix==allowed then return folder..base end end
end
local function stem(path,group)
  path=canonical(path)
  local rule=groups[group]
  local folder=rule.root
  if player==0 and group=='rig' and path:sub(1,#'/settings/hotw/rig-cache/')=='/settings/hotw/rig-cache/' then folder='/settings/hotw/rig-cache/' end
  return stemIn(path,rule,folder)
end
local function prune(folder)
  if type(FS.directoryRemove)=='function' and FS:directoryExists(folder) and #(FS:findFiles(folder,'*',0,true,true) or {})==0 then FS:directoryRemove(folder) end
end
local function pruneSplit()
  if player==0 then return end
  for _,mirror in ipairs({'','/temp'})do
    prune(mirror..base);prune(mirror..splitRoot)
  end
end
local function clean(group,keep,extra)
  local folder=groups[group].root
  local folders={folder,'/temp'..folder}
  if player==0 and group=='rig' then folders[#folders+1]='/settings/hotw/rig-cache/';folders[#folders+1]='/temp/settings/hotw/rig-cache/' end
  local kept,second=stem(keep,group),stem(extra,group)
  for _,folder in ipairs(folders) do
    for _,path in ipairs(FS:findFiles(folder,'*',0,true,false) or {}) do
      local asset=stem(path,group)
      if asset and asset~=kept and asset~=second then FS:removeFile(path) end
    end
  end
  -- Remove only empty legacy HOTW folders; never remove the game's temp root
  -- or a folder containing unrelated files/subdirectories.
  prune('/temp'..groups[group].root);prune('/temp/temp/hotw/')
end
function M.clean(keep,extra) clean('rig',keep,extra) end
function M.cleanFullBody(keep,extra) clean('body',keep,extra) end
function M.bodyDirectory()return groups.body.root end
function M.cleanPedals(keep,extra) clean('pedals',keep,extra) end
function M.cleanPassengers()clean('passengers')end
function M.passengerDirectory()return groups.passengers.root end
function M.pruneDirectories()
  for _,rule in pairs(groups)do prune(rule.root);prune('/temp'..rule.root) end
  pruneSplit()
end
function M.removePassenger(path)
  local asset=stem(path..'.dae','passengers')
  if not asset then return end
  for _,mirror in ipairs({'','/temp'})do
    for _,suffix in ipairs(groups.passengers.suffixes)do FS:removeFile(mirror..asset..suffix) end
    prune(mirror..groups.passengers.root)
  end
  pruneSplit()
end
function M.cleanLegacySplit()
  for _,root in ipairs({'/temp/hotw/','/temp/temp/hotw/'})do
    for _,directory in ipairs(FS:findFiles(root,'player-*',0,false,true) or {})do
      directory=directory:gsub('\\','/'):gsub('/$','')
      if directory:sub(1,1)~='/' then directory='/'..directory end
      if directory:sub(1,#root)==root and directory:sub(#root+1):match('^player%-%d+$') then
        for _,rule in pairs(groups)do
          local folder=directory..'/'..rule.root:match('([^/]+/)$')
          for _,file in ipairs(FS:findFiles(folder,'*',0,true,false) or {})do
            local path=file:gsub('\\','/')
            if path:sub(1,1)~='/' then path='/'..path end
            if stemIn(path,rule,folder) then FS:removeFile(path) end
          end
          prune(folder)
        end
        prune(directory..'/')
      end
    end
  end
end
function M.nativeShape(asset)
  -- Loading a DAE makes the importer prepend /temp/ to its virtual path.
  -- Compile explicitly, then load the binary so all files share one folder.
  assert(stem(asset,'rig') or stem(asset,'body') or stem(asset,'pedals')or stem(asset,'passengers'),'Unexpected temporary shape path')
  assert(asset:sub(-4)=='.dae','Expected a temporary COLLADA source')
  -- A distinct binary basename prevents Resource2 from treating it as a
  -- cached DAE and importing the source again through its legacy cache path.
  local compiled=asset:sub(1,-5)..'_native.cdae'
  local folder=asset:match('^(.*/)');local materials=folder..'main.materials.json'
  local original=FS:fileExists(materials) and readFile(materials) or nil
  local ok,result=pcall(compileCollada,asset,compiled,'',false)
  if original then assert(writeFile(materials,original)~=false,'Could not restore temporary material metadata')
  elseif FS:fileExists(materials) then assert(FS:renameFile(materials,asset:sub(1,-5)..'_materials.json')==0,'Could not organize temporary material metadata') end
  -- compileCollada may itself leave an intermediate cache beside its input.
  -- Once the explicit binary exists, that mirrored intermediate is unused.
  local mirror='/temp'..asset:sub(1,-5)
  for _,suffix in ipairs({'.cdae','.dae.asset.json','.cdae.asset.json'}) do FS:removeFile(mirror..suffix) end
  prune('/temp'..folder);prune('/temp/temp/hotw/')
  assert(ok and result==0 and FS:fileExists(compiled),'Could not compile the temporary model: '..tostring(result))
  return compiled
end
function M.write(xml,current)
  serial=serial+1
  local asset=root..'driver-'..tostring(os.time())..'-'..serial..'.dae'
  M.clean(current)
  FS:directoryCreate(root,true)
  assert(writeFile(asset,xml)~=false and readFile(asset)==xml,'Could not prepare the hand preview.')
  return asset
end
function M.owned(path) return stem(path,'rig')~=nil end
return M
end
local instance=newInstance(require,0)
instance.newInstance=newInstance
return instance
