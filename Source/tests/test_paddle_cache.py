# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Paddle cleanup owns exact catalog basenames, never directories or other assets."""
from pathlib import Path
import json,sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
lua.execute('''
local roots={'/temp/hotw/paddle-meshes/','/temp/temp/hotw/paddle-meshes/'}
local disk,dirs={},{}
local preserved={
 ['/vehicles/test/hotw_paddle_known.cdae']='vehicle',
 ['/temp/hotw/other/hotw_paddle_known.cdae']='neighbor',
 ['/temp/temp/another-mod/hotw_paddle_known.cdae']='other mod'}
for _,folder in ipairs(roots)do
 dirs[folder]=true
 for _,tail in ipairs({'notes.txt','main.materials.json','hotw_paddle_unknown.cdae','hotw_paddle_known.cdae.backup','hotw_paddle_known.cdae.bak','nested/hotw_paddle_known.cdae','../other/hotw_paddle_known.cdae'})do preserved[folder..tail]='untouched'end
end
for path,value in pairs(preserved)do disk[path]=value end
jsonReadFile=function(path)assert(path=='/hotw/paddleCatalog.json');return{meshes={known={}}}end
FS={findFiles=function(_,folder)
 local out={}for path in pairs(disk)do if path:sub(1,#folder)==folder then out[#out+1]=path end end;return out end,
 removeFile=function(_,path)assert(not preserved[path],'Touched unowned file: '..path);disk[path]=nil end,
 directoryExists=function(_,folder)return dirs[folder]end,
 directoryRemove=function(_,folder)
 assert(folder==roots[1]or folder==roots[2],'Removed parent or unowned directory')
 for p in pairs(disk)do assert(p:sub(1,#folder)~=folder,'Removed nonempty directory')end
 dirs[folder]=nil
 end}
local meshes=require('hotw/paddleMeshes')
for iteration=1,100 do
 for _,folder in ipairs(roots)do for _,suffix in ipairs({'.dae','.cdae','.dae.asset.json','.cdae.asset.json'})do disk[folder..'hotw_paddle_known'..suffix]='owned'end end
 assert(meshes.clear()==8,'Incomplete owned paddle cleanup')
 for path,value in pairs(preserved)do assert(disk[path]==value,'Unowned file changed: '..path)end
 for _,folder in ipairs(roots)do assert(dirs[folder],'Folder with unknown files removed')end
end
assert(meshes.clear()==0,'Cleanup is not idempotent')
for _,folder in ipairs(roots)do for path in pairs(disk)do if path:sub(1,#folder)==folder then disk[path]=nil end end end
meshes.clear();assert(not dirs[roots[1]]and not dirs[roots[2]],'Empty owned folders not pruned')
''')
# The game can reload cars when an imported mesh is deleted mid-mission.
text=(root/'mod/lua/ge/extensions/hotw.lua').read_text(encoding='utf-8')
clear="require('hotw/paddleMeshes').clear()"
assert f'if scenetree and not scenetree.MissionGroup then {clear} end' in text
unload,mission_end=text.split('M.onExtensionUnloaded = function()',1)[1].split('M.onClientEndMission = function()',1)
assert clear not in unload
assert clear in mission_end.split('M.onPreRender =',1)[0]
print('PASS: 100 cleanup cycles, both temp paths, exact names/extensions, foreign files protected, empty folders only, imported meshes kept until mission end.')
