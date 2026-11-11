# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Check Hub root extraction and scoped migration without touching real user files."""
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'tools/vendor'))
from lupa.luajit21 import LuaRuntime

lua = LuaRuntime(unpack_returned_tuples=True)
lua.execute("package.path=.....'/?.lua;'..package.path", (root / 'mod/lua/common').as_posix())
lua.execute('''
local hub=require('hotw/characterHub')
local source='/hotw/tools/HOTW-Hub.exe'
local destination='/hotw/HOTW-Hub.exe'
local previous='/hotw/characters/HOTW-Hub.exe'
local foreign='/hotw/characters/custom/source.blend'
local created,moved,deleted,explored
local files
local windows,denyLegacy,badHash=true,false,false
Engine={Platform={getOSInfo=function()return {type=windows and 'windows'or'linux'}end,
 exploreFolder=function(path)explored=path end}}
FS={
 fileExists=function(_,path)return files[path]~=nil end,
 directoryCreate=function(_,path)assert(path=='/hotw/');created=created+1 end,
 copyFile=function(_,from,to)assert(from==source and to:match('^/hotw/HOTW%-Hub%.exe%.installing%-'));files[to]=files[from];return 0 end,
 renameFile=function(_,from,to)
  assert(to==destination and (from==previous or from:match('^/hotw/HOTW%-Hub%.exe%.installing%-')))
  if from==previous and denyLegacy then return 1 end
  assert(not files[to]);files[to]=files[from];files[from]=nil;moved=moved+1;return 0
 end,
 removeFile=function(_,path)assert(path:match('^/hotw/HOTW%-Hub%.exe%.installing%-'));files[path]=nil;deleted=deleted+1 end
}
jsonReadFile=function(path)assert(path=='/hotw/tools/hub.json');return {size=7,sha256='good'}end
hashStringSHA256=function(bytes)return badHash and 'bad'or'good'end
io={open=function(path)assert(files[path]);return {read=function()return files[path]end,close=function()end}end}
local function reset()
 files={[source]='bundled',[foreign]='keep source',['/hotw/characters/custom/character.json']='keep metadata'}
 created,moved,deleted,explored=0,0,0,nil;windows,denyLegacy,badHash=true,false,false
end
reset();assert(hub.prepare());assert(files[destination]=='bundled'and moved==1 and deleted==0)
assert(files[foreign]=='keep source');assert(hub.openFolder().success and explored=='/hotw/')
reset();files[previous]='newer user app';assert(hub.prepare())
assert(files[destination]=='newer user app'and not files[previous]and moved==1,'Legacy Hub was not migrated intact')
assert(files[foreign]=='keep source')
reset();files[destination]='existing app';files[previous]='legacy app';assert(hub.prepare())
assert(files[destination]=='existing app'and files[previous]=='legacy app'and moved==0,'Existing root executable was replaced')
reset();files[previous]='running app';denyLegacy=true;assert(hub.prepare())
assert(files[destination]=='bundled'and files[previous]=='running app'and files[foreign]=='keep source')
reset();badHash=true;assert(not hub.prepare());assert(not files[destination]and deleted==1)
assert(files[foreign]=='keep source','Extraction cleanup removed a character asset')
reset();windows=false;assert(not hub.prepare());assert(hub.openFolder().success and explored=='/hotw/'and not files[destination])
''')
print('PASS: Hub extracts to hotw root, migrates only its legacy executable, verifies bundled bytes and preserves character files')
