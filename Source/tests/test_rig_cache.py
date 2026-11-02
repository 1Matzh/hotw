# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
lua.execute('''
local disk={['/settings/hotw/wheels.json']='profile',
 ['/settings/hotw/rig-cache/readme.txt']='keep',
 ['/settings/hotw/rig-cache/driver-1-1.dae']='old',
 ['/settings/hotw/rig-cache/driver-1-1_actor.cs']='old',
 ['/temp/settings/hotw/rig-cache/driver-1-1.cdae']='old',
 ['/temp/temp/another-mod/body-4-1.cdae']='foreign',
 ['/temp/temp/hotw/full-body/notes/readme.txt']='foreign',
 ['/temp/hotw/full-body/body-1-1.cdae.backup']='foreign',
 ['/temp/hotw/full-body/../another-mod/body-1-1.cdae']='foreign',
 ['/hotw/characters/brian/materials.json']='packaged',
 ['/hotw/rigged/main.materials.json']='importer-generated'}
local directories={['/temp/temp/']=true,['/temp/temp/hotw/']=true,
 ['/temp/temp/hotw/full-body/']=true,['/temp/temp/hotw/pedals/']=true,
 ['/temp/temp/hotw/rig-cache/']=true}
FS={directoryCreate=function() end,fileExists=function(_,p) return disk[p]~=nil end,
directoryExists=function(_,p) return directories[p]==true end,
directoryRemove=function(_,p)
 assert(p:match('^/temp/temp/hotw/'),'Cleanup must never delete the game temp roots')
 for name in pairs(disk) do assert(name:sub(1,#p)~=p,'Cleanup deleted a nonempty directory') end
 directories[p]=nil
end,
renameFile=function(_,from,to) disk[to]=assert(disk[from]);disk[from]=nil;return 0 end,
findFiles=function(_,folder) local r={} for p in pairs(disk) do if p:sub(1,#folder)==folder then r[#r+1]=p end end return r end,
removeFile=function(_,p) disk[p]=nil end}
function writeFile(p,v) disk[p]=v end
function readFile(p) return disk[p] end
local cache=require('hotw/rigCache')
local compileCount=0
function compileCollada(source,target,metadata,validate)
  compileCount=compileCount+1
  assert(metadata=='' and validate==false and target==source:gsub('%.dae$','_native.cdae'))
  disk['/temp'..source:gsub('%.dae$','.cdae')]='intermediate'
  disk[source:match('^(.*/)')..'main.materials.json']='generated-materials'
  disk[target]='binary';return 0
end
disk['/temp/hotw/full-body/body-9-9.dae']='source'
assert(cache.nativeShape('/temp/hotw/full-body/body-9-9.dae')=='/temp/hotw/full-body/body-9-9_native.cdae')
assert(compileCount==1 and disk['/temp/hotw/full-body/body-9-9_native.cdae'])
assert(not disk['/temp/temp/hotw/full-body/body-9-9.cdae'])
assert(disk['/temp/hotw/full-body/body-9-9_materials.json']=='generated-materials')
assert(not disk['/temp/hotw/full-body/main.materials.json'])
assert(not pcall(cache.nativeShape,'/vehicles/test/test.dae'),'Compiler must not change vehicle files')
cache.cleanFullBody()
disk['/temp/hotw/full-body/body-9-10.dae']='source'
disk['/temp/hotw/full-body/main.materials.json']='unrelated-original'
cache.nativeShape('/temp/hotw/full-body/body-9-10.dae')
assert(disk['/temp/hotw/full-body/main.materials.json']=='unrelated-original','Compiler changed unrelated material metadata')
cache.cleanFullBody()
disk['/temp/temp/hotw/rig-cache/driver-2-2.cdae']='compiled'
disk['/temp/hotw/rig-cache/driver-2-2.dae.asset.json']='metadata'
disk['/temp/hotw/rig-cache/driver-2-2_notes.txt']='keep'
disk['/temp/hotw/full-body/body-2-2.dae']='body'
disk['/temp/temp/hotw/full-body/body-2-2.cdae']='compiled-body'
disk['/temp/hotw/full-body/body-2-2.dae.asset.json']='metadata'
disk['/temp/hotw/full-body/body-2-2_notes.txt']='keep'
disk['/temp/hotw/pedals/probe-2-2_source.cdae']='source'
disk['/temp/temp/hotw/pedals/probe-2-2.cdae']='compiled-probe'
disk['/temp/hotw/pedals/probe-2-2_source.cdae.asset.json']='metadata'
disk['/temp/hotw/pedals/readme.txt']='keep'
disk['/temp/vehicles/custom/body-2-2.cdae']='foreign'
local current
for i=1,100 do
 local next=cache.write('new-'..i,current)
 if current then assert(disk[current],'Do not remove a loaded shape during preparation') end
 cache.clean(next); current=next
 local count=0
 for p in pairs(disk) do if cache.owned(p) then count=count+1 end end
 assert(count==1,'Unbounded cache growth')
end
assert(disk['/settings/hotw/wheels.json']=='profile')
assert(disk['/settings/hotw/rig-cache/readme.txt']=='keep')
assert(not disk['/temp/settings/hotw/rig-cache/driver-1-1.cdae'])
cache.clean(); assert(not disk[current])
assert(not disk['/temp/temp/hotw/rig-cache/driver-2-2.cdae'])
assert(not disk['/temp/hotw/rig-cache/driver-2-2.dae.asset.json'])
assert(disk['/temp/hotw/full-body/body-2-2.dae'],'Rig cleanup touched the loaded body')
cache.cleanFullBody('/temp/hotw/full-body/body-2-2.dae')
assert(disk['/temp/temp/hotw/full-body/body-2-2.cdae'],'Keep must also protect the compiled mirror')
cache.cleanPedals()
assert(not disk['/temp/hotw/pedals/probe-2-2_source.cdae'] and not disk['/temp/temp/hotw/pedals/probe-2-2.cdae'])
assert(not disk['/temp/hotw/pedals/probe-2-2_source.cdae.asset.json'])
cache.cleanFullBody()
assert(not disk['/temp/hotw/full-body/body-2-2.dae'] and not disk['/temp/temp/hotw/full-body/body-2-2.cdae'])
assert(not disk['/temp/hotw/full-body/body-2-2.dae.asset.json'])
assert(disk['/temp/hotw/full-body/body-2-2_notes.txt'] and disk['/temp/hotw/rig-cache/driver-2-2_notes.txt'])
assert(disk['/temp/hotw/pedals/readme.txt'] and disk['/temp/vehicles/custom/body-2-2.cdae'])
-- Repeated map loads/imports retain one complete generation, never all CDAEs.
for i=1,100 do
  local stem='/temp/hotw/full-body/body-3-'..i
  for _,suffix in ipairs({'.dae','.cs','_actor.cs','_pose.cs','_inspect.cs','.dae.asset.json'}) do disk[stem..suffix]='body' end
  disk['/temp'..stem..'.cdae']='compiled'
  cache.cleanFullBody(stem..'.dae')
  local count=0
  for path in pairs(disk) do if path:find('/full-body/body-3-',1,true) then count=count+1 end end
  assert(count==7,'Full-body import cache is growing')
end
cache.cleanFullBody()
assert(directories['/temp/temp/'] and directories['/temp/temp/hotw/full-body/'],'Unrelated content must preserve its parent directories')
assert(not directories['/temp/temp/hotw/pedals/'],'Empty owned mirror should be removed')
for path,expected in pairs({
 ['/temp/temp/another-mod/body-4-1.cdae']='foreign',
 ['/temp/temp/hotw/full-body/notes/readme.txt']='foreign',
 ['/temp/hotw/full-body/body-1-1.cdae.backup']='foreign',
 ['/temp/hotw/full-body/../another-mod/body-1-1.cdae']='foreign',
 ['/hotw/characters/brian/materials.json']='packaged',
 ['/hotw/rigged/main.materials.json']='importer-generated'
}) do assert(disk[path]==expected,'Cache cleanup changed an unowned file: '..path) end
''')
print('PASS: 100 rig swaps and 100 body imports stay bounded, including compiled mirrors/metadata; loaded models and unrelated files preserved.')
