# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Verify game-owned Hub sessions and browser fallback without executables."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
lua.execute("package.path=.....'/?.lua;'..package.path",(root/'mod/lua/common').as_posix())
lua.execute("package.path=.....'/?.lua;'..package.path",(root/'addons/hotw-hub/mod/lua/common').as_posix())
extension=(root/'mod/lua/ge/extensions/hotw.lua').read_text(encoding='utf-8')
lifecycle=extension[extension.index('local function modId('):extension.index('local function occupantMeshesNeedRefresh(')]
lua.execute(r"""
local bridgeFile,lifecycle=...
local url='http://127.0.0.1:12345/hub/#port=12345&session=test'
local stopped=0
package.loaded['hotw/hubBridge']={start=function()return {url=url}end,stop=function()stopped=stopped+1 end,step=function()end}
local installed=false
local userPath='C:/BeamNG.drive/current/'
local directoryCreated,explored=false,0
FS={fileExists=function()return installed end,getUserPath=function()return userPath end,
 directoryExists=function(_,path)assert(path=='/hotw/characters/');return directoryCreated end,
 directoryCreate=function(_,path,recursive)assert(path=='/hotw/characters/'and recursive);directoryCreated=true;return true end}
Engine={generateUUID=function()return 'test' end,Platform={exploreFolder=function(path)
 assert(path=='/hotw/characters/'and directoryCreated);explored=explored+1
end}}
hashStringSHA256=function()return 'test-session' end
jsonEncode=function()return '{}' end
jsonReadFile=function()return {schema=1,protocol=1,skeleton='hotw-humanoid-v4'}end
local hub=require('hotw/characterHub')
assert(hub.downloadLocation()=='C:/BeamNG.drive/current/hotw/characters')
userPath=[[C:\BeamNG.drive\current\]]
assert(hub.downloadLocation()==[[C:\BeamNG.drive\current\hotw\characters]])
userPath='/home/driver/BeamNG.drive/current/'
assert(hub.downloadLocation()=='/home/driver/BeamNG.drive/current/hotw/characters')
assert(not hub.available()and hub.open().addonRequired and not package.loaded['hotw/hubAddon'])
local refreshes=0
local hooks={}
local lifecycleChunk=assert(loadstring(lifecycle))
setfenv(lifecycleChunk,setmetatable({M=hooks,characterHub=hub,guihooks={trigger=function(event)
 assert(event=='HotwCharactersChanged');refreshes=refreshes+1
end}},{__index=_G}))
lifecycleChunk()
installed=true;hooks.onModActivated({modID='HOTWHUB'})
assert(hub.available())
local copied
setClipboard=function(value)copied=value end
local browserOpened=false
openWebBrowser=function()browserOpened=true;return true end
local info=hub.connectionInfo()
assert(info.success and info.url=='http://127.0.0.1:12345/hub/' and info.path==hub.downloadLocation())
assert(not browserOpened and not info.opened and not copied)
openWebBrowser=nil
assert(hub.open().success and not hub.open().opened)
openWebBrowser=function(value)assert(value==url);return false end
assert(hub.open().success and not hub.open().opened)
openWebBrowser=function(value)assert(value==url);return true end
assert(hub.open().opened)
assert(hub.copyLink().success and copied==url)
installed=false;hooks.onModDeactivated({modID='HOTWHUB'})
assert(stopped==1 and not hub.available() and hub.open().addonRequired)
installed=true;hooks.onModActivated({modID='HOTWHUB'})
assert(refreshes==3 and hub.available() and hub.open().success)
package.loaded['hotw/hubBridge'].start=function()error('unavailable')end
assert(not hub.open().success and not hub.copyLink().success)
local bridge=assert(loadfile(bridgeFile))()
assert(bridge.allowed('characters/test-driver/fullbody.xml',false))
assert(bridge.allowed('characters/test-driver/textures/skin.dds',false))
for _,path in ipairs({'../settings/settings.json','characters/default/character.json',
 'characters/test-driver/evil.lua','characters/test-driver/../default/character.json',
 'characters/test-driver/textures/evil.exe'})do assert(not bridge.allowed(path,false),path)end
package.loaded['socket.socket']={gettime=function()return 1 end,tcp=function()
 return {settimeout=function()end,bind=function()return true end,listen=function()return true end,
 getsockname=function()return '127.0.0.1',12345 end,close=function()end}
end}
bridge.start()
local function upvalue(fn,name)
 for index=1,60 do
  local key,value=debug.getupvalue(fn,index)
  if key==name then return value end
  if not key then break end
 end
 error('Missing '..name)
end
local headers=upvalue(upvalue(bridge.step,'pump'),'headers')
local function folderRequest(method,query,auth,origin,length)
 local request=method..' /open-characters-folder'..query..' HTTP/1.1\r\nHost: 127.0.0.1:12345\r\n'
  ..'Origin: '..origin..'\r\nAuthorization: Bearer '..auth..'\r\nContent-Length: '..length..'\r\n\r\n'
 local client={buffer=request}
 headers(client)
 return client.output
end
local origin='http://127.0.0.1:12345'
assert(not pcall(folderRequest,'POST','?path=mods','test-session',origin,0))
assert(not pcall(folderRequest,'GET','','test-session',origin,0))
assert(not pcall(folderRequest,'POST','','invalid',origin,0))
assert(not pcall(folderRequest,'POST','','test-session','http://127.0.0.1:23333',0))
assert(not pcall(folderRequest,'POST','','test-session',origin,1))
assert(explored==0 and not directoryCreated)
assert(folderRequest('POST','?path=','test-session',origin,0):find('200 OK')and explored==1 and directoryCreated)
bridge.stop();bridge.step()
local storage=require('hotw/characterStorage')
local old='/hotw/characters/'
local target='/settings/hotw/characters/'
local data={
 [old..'ada/character.json']={id='ada'},
 [old..'ada/materials.json']={hotw_ada={Stages={{baseColorMap=old..'ada/textures/jacket.dds'}}}},
 [old..'ada/textures/jacket.dds']='texture'
}
local directories={['/settings/']=true,[old]=true,[old..'ada/']=true,[old..'ada/textures/']=true}
local function dir(path)return path:sub(-1)=='/' and path or path..'/'end
FS.fileExists=function(_,path)return data[path]~=nil end
FS.directoryExists=function(_,path)return directories[dir(path)]==true end
FS.directoryCreate=function(_,path)directories[dir(path)]=true;return true end
FS.removeFile=function(_,path)data[path]=nil;return true end
FS.directoryRemove=function(_,path)directories[dir(path)]=nil;return true end
FS.findFiles=function(_,path,pattern,depth,files,folders)
 local values={}
 local function collect(entries)
  for file in pairs(entries)do
   local name=file:sub(#path+1):gsub('/$','')
   if file:sub(1,#path)==path and #name>0 and (depth<0 or not name:find('/',1,true))
     and (pattern=='*'or name==pattern)then values[#values+1]=file end
  end
 end
 if files then collect(data)end
 if folders then collect(directories)end
 return values
end
local failCopy=true
FS.copyFile=function(_,source,path)
 if failCopy and source:find('%.dds$')then return 1 end
 data[path]=data[source]
 return data[path] and 0 or 1
end
jsonReadFile=function(path)return data[path]end
jsonWriteFile=function(path,value)data[path]=value;return true end
readFile=function(path)return data[path]end
assert(storage.browse('').success and storage.browse('settings').success)
assert(storage.state().cacheRisk and not storage.preview('settings/hotw/characters').cacheRisk)
for _,path in ipairs({'C:/elsewhere','../escape','settings/../escape','mods/repo','settings/NUL','settings/hotw.'})do
 assert(not storage.preview(path).success,path)
end
local source={{id='ada',directory=old..'ada/'}}
data[old..'ada/notes.txt']='preserve local notes'
assert(not storage.save('settings/hotw/characters',source).success)
assert(storage.root()==old and data[target..'ada/hotw-pending.json'])
failCopy=false
assert(not storage.save('hotw/characters/inside-current',source).success)
assert(storage.save(userPath..'settings/hotw/characters',source).success)
assert(storage.root()==target and data[target..'ada/textures/jacket.dds']=='texture')
assert(not data[old..'ada/character.json'] and not data[old..'ada/textures/jacket.dds'])
assert(data[old..'ada/notes.txt']=='preserve local notes' and not data[target..'ada/hotw-pending.json'])
local configured={id='ada',directory=target..'ada/',materials=target..'ada/materials.json'}
local result=data[storage.materialFile(configured)]
assert(result.hotw_ada.Stages[1].baseColorMap==target..'ada/textures/jacket.dds')
assert(upvalue(headers,'location')('characters/ada/character.json')==target..'ada/character.json')
assert(upvalue(headers,'location')('hub-transactions/ada/transaction.json')==target..'.hotw-transactions/ada/transaction.json')
package.loaded['hotw/characterStorage']=nil
storage=require('hotw/characterStorage')
assert(storage.root()==target)
data['/settings/hotw/character-storage.json'].legacyScanned=nil
data[old..'ada/character.json']=data[target..'ada/character.json']
data[old..'ada/textures/jacket.dds']=data[target..'ada/textures/jacket.dds']
directories[old..'ada/textures/']=true
assert(storage.finishMove({configured}))
assert(not data[old..'ada/textures/jacket.dds'] and data[old..'ada/notes.txt'])
local another='/settings/hotw/other/'
directories[another..'ada/']=true
data[another..'ada/character.json']='different package'
assert(not storage.save('settings/hotw/other',{configured}).success)
assert(storage.root()==target and data[another..'ada/character.json']=='different package')
data[another..'ada/character.json']=nil
directories[another..'ada/']=nil
local remove=FS.removeFile
FS.removeFile=function(self,path)
 if path==target..'ada/textures/jacket.dds'then return false end
 return remove(self,path)
end
local moved=storage.save('settings/hotw/other',{configured})
assert(moved.success and moved.message and storage.root()==another)
assert(data[target..'ada/textures/jacket.dds'] and data[another..'ada/textures/jacket.dds'])
FS.removeFile=remove
assert(storage.finishMove({}))
assert(not data[target..'ada/textures/jacket.dds'] and data[another..'ada/textures/jacket.dds'])

-- The previous addon must be reachable so the player can update it from its own page.
hub.stop()
package.loaded['hotw/characterHub']=nil
hub=require('hotw/characterHub')
data['/hotw/hub/addon.json']={schema=1,protocol=1,skeleton='hotw-humanoid-v4',version='1.0.3'}
data['/lua/common/hotw/hubAddon.lua']=true
local oldAddon={connectionInfo=function()return {success=true,url=url}end,
 open=function()return {success=true}end,copyLink=function()return {success=true}end,stop=function()end}
package.loaded['hotw/hubAddon']=oldAddon
local oldInfo=hub.connectionInfo()
assert(oldInfo.success and oldInfo.url==url and oldInfo.customFolderUnavailable and not oldInfo.canChangeFolder)
assert(oldInfo.relative=='hotw/characters' and oldInfo.cacheRisk and oldInfo.path==hub.downloadLocation())
assert(hub.open().success and hub.copyLink().success and hub.openFolder().success)
assert(not hub.changeFolder('settings/hotw/custom').success and storage.root()==another)
local archive='/mods/hotw-hub-addon-1.0.3.zip'
data['/hotw/hub-addon-update.json']={schema=1,archive=archive,version='1.0.4'}
assert(not hub.isUpdateRemount(archive))
data['/hotw/hub/addon.json'].version='1.0.4'
assert(hub.isUpdateRemount(archive) and not hub.isUpdateRemount('/mods/other.zip'))
oldAddon.canChangeFolder=function()return false end
local currentInfo=hub.connectionInfo()
assert(currentInfo.canChangeFolder and not currentInfo.customFolderUnavailable and currentInfo.relative=='settings/hotw/other')
assert(currentInfo.path==hub.downloadLocation() and storage.root()==another)
""",(root/'addons/hotw-hub/mod/lua/common/hotw/hubBridge.lua').as_posix(),lifecycle)
print('PASS: Hub lifecycle, folder migration, material rebasing and update access with the previous addon.')
