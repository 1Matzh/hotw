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
lua.execute("""
local url='http://127.0.0.1:12345/hub/#port=12345&session=test'
package.loaded['hotw/hubBridge']={start=function()return {url=url}end,stop=function()end,step=function()end}
local installed=false
FS={fileExists=function()return installed end}
jsonReadFile=function()return {schema=1,protocol=1,skeleton='hotw-humanoid-v4'}end
local hub=require('hotw/characterHub')
assert(not hub.available()and hub.open().addonRequired and not package.loaded['hotw/hubAddon'])
installed=true;hub.stop()
assert(hub.available())
local copied
setClipboard=function(value)copied=value end
assert(hub.open().success and not hub.open().opened)
openWebBrowser=function(value)assert(value==url);return false end
assert(hub.open().success and not hub.open().opened)
openWebBrowser=function(value)assert(value==url);return true end
assert(hub.open().opened)
assert(hub.copyLink().success and copied==url)
package.loaded['hotw/hubBridge'].start=function()error('unavailable')end
assert(not hub.open().success and not hub.copyLink().success)
local bridge=assert(loadfile(...))()
assert(bridge.allowed('characters/test-driver/fullbody.xml',false))
assert(bridge.allowed('characters/test-driver/textures/skin.dds',false))
for _,path in ipairs({'../settings/settings.json','characters/default/character.json',
 'characters/test-driver/evil.lua','characters/test-driver/../default/character.json',
 'characters/test-driver/textures/evil.exe'})do assert(not bridge.allowed(path,false),path)end
bridge.stop();bridge.step()
""",(root/'addons/hotw-hub/mod/lua/common/hotw/hubBridge.lua').as_posix())
print('PASS: game-generated Hub session, browser/clipboard fallback, scoped paths and idle shutdown.')
