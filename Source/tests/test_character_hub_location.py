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
""",(root/'addons/hotw-hub/mod/lua/common/hotw/hubBridge.lua').as_posix(),lifecycle)
print('PASS: Hub session lifecycle on addon toggles, browser fallback, platform paths and opening of the fixed characters folder.')
