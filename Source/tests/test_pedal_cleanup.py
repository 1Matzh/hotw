# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Native extraction must release mirrored files and objects on any failure."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
lua.execute('''
local disk={['/vehicles/test/test.cdae']='compressed-custom_pad'}
local objects={};local deleted=0;local failWrite=false
FS={directoryCreate=function() end,fileExists=function(_,p) return disk[p]~=nil end,
findFiles=function(_,folder,pattern) local result={};for p in pairs(disk) do
  if p:sub(1,#folder)==folder and (pattern=='*' or p:sub(-5)=='.cdae') then result[#result+1]=p end
end;return result end,
removeFile=function(_,p) disk[p]=nil end}
function writeFile(p,raw) if failWrite and p:find('_copy.cs',1,true) then return false end;disk[p]=raw end
function compileCollada(source,target) assert(source:find('/temp/hotw/pedals/',1,true) and target==source:gsub('%.dae$','_native.cdae'));disk[target]='seed';return 0 end
io.open=function(path,mode)
  if mode=='rb' and not disk[path] then return end
  return {write=function(_,raw) disk[path]=raw;return true end,read=function() return disk[path] end,close=function() end}
end
scenetree={findObject=function(name) return objects[name] end}
TorqueScriptLua={exec=function(path)
  if not path:find('_copy.cs',1,true) then return end
  local serial=assert(path:match('probe%-%d+%-(%d+)_copy.cs$'))
  for _,name in ipairs({'hotwPedalSource'..serial,'hotwPedalProbe'..serial}) do for _,suffix in ipairs({'','Data','Loader'}) do
    local key=name..suffix
    objects[key]={delete=function() objects[key]=nil;deleted=deleted+1 end}
  end end
  local stem=path:gsub('_copy.cs$','')
  disk['/temp'..stem..'.cdae']='compiled';disk[stem..'.dae.asset.json']='metadata'
  error('Injected native extraction failure')
end}
local geometry=require('hotw/pedalGeometry')
geometry.measure=function() error('Needs native decoding') end
local data={vehicleDirectory='/vehicles/test/'}
for i=1,20 do
  failWrite=i%2==0
  geometry.clear()
  geometry.request(data,{custom_pad=true})
  geometry.step()
  assert(not next(objects),'Failed extraction leaked native objects')
  for path in pairs(disk) do assert(path:sub(1,10)=='/vehicles/','Failed extraction leaked temporary files: '..path) end
end
assert(deleted==60,'Cleanup did not release every partially created native object')
assert(disk['/vehicles/test/test.cdae'],'Cleanup touched the source vehicle')
''')
print('PASS: 20 failed native extractions release source copies, compiled mirrors, metadata and partial objects; source vehicle preserved.')
lua.execute('''
local old='/temp/hotw/player-1/full-body/body-123-1_native.cdae'
local foreign='/temp/hotw/player-1/full-body/notes.txt'
local dirs={['/temp/hotw/player-1/']=true,['/temp/hotw/player-1/full-body/']=true}
local disk={[old]=true,[foreign]=true}
FS={
  directoryExists=function(_,path)return dirs[path]end,
  findFiles=function(_,folder,_,_,files,directories)
    local result={}
    if files then
      for path in pairs(disk)do
        if path:sub(1,#folder)==folder and not path:sub(#folder+1):find('/') then result[#result+1]=path end
      end
    end
    if directories then
      for path in pairs(dirs)do
        if path:sub(1,#folder)==folder and path:sub(#folder+1):match('^[^/]+/$') then result[#result+1]=path end
      end
    end
    return result
  end,
  removeFile=function(_,path)disk[path]=nil end,
  directoryRemove=function(_,path)dirs[path]=nil end,
}
local cache=require('hotw/rigCache')
cache.cleanLegacySplit()
assert(not disk[old] and disk[foreign] and dirs['/temp/hotw/player-1/'],'Legacy cleanup removed foreign contents')
disk[foreign]=nil
cache.cleanLegacySplit()
assert(not next(dirs),'Empty legacy directories survived')
local p1,p2=cache,cache.newInstance(require,1)
assert(p1.bodyDirectory()=='/temp/hotw/full-body/')
assert(p2.bodyDirectory()=='/temp/hotw/splitscreen/player-1/full-body/')
local stem=p2.passengerDirectory()..'passenger-123-1'
disk[stem..'_native.cdae']=true
disk[p1.passengerDirectory()..'passenger-123-1_native.cdae']=true
p2.removePassenger(stem)
assert(not disk[stem..'_native.cdae'] and disk[p1.passengerDirectory()..'passenger-123-1_native.cdae'])
''')
print('PASS: split-screen caches use a dedicated directory; stale owned files and empty legacy directories are cleaned without touching shared or foreign files.')
