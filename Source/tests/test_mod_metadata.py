# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Local mod IDs must resolve through the stock UI activateModId path."""
from pathlib import Path
from zipfile import ZipFile
import json,re,sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
native=Path('G:/SteamLibrary/steamapps/common/BeamNG.drive/lua/ge/extensions/core/modmanager.lua').read_text()
infoPath=root/'mod/mod_info/handsonthewheel/info.json'
info=json.loads(infoPath.read_text())
assert info['tagid']==infoPath.parent.name.upper()=='HANDSONTHEWHEEL'
assert info['icon']=='icon.jpg' and (infoPath.parent/info['icon']).is_file()
# Local identity only: do not invent online repository IDs or subscriptions.
assert not any(k in info for k in ('resource_id','current_version_id','resource_version_id','user_id'))

def extract(name):
    match=re.search(r'local function '+name+r'\([^\n]*\).*?\nend',native,re.S)
    assert match,name
    return match.group(0)

lua=LuaRuntime(unpack_returned_tuples=True)
lua.globals().metadata=lua.table_from(info)
for name in ('applyModInfo','getModNameFromID','activateModId','activateMod','deactivateModId','deactivateMod'):
    lua.globals()[name+'Source']=extract(name)
lua.globals().bootstrap=(root/'mod/scripts/hotw/modScript.lua').read_text()
lua.execute('''
function deepcopy(t)if type(t)~='table'then return t end local out={}for k,v in pairs(t)do out[k]=deepcopy(v)end return out end
local mods={['hotw-0.4.1']={fullpath='/mods/hotw-0.4.1.zip',active=false},
 unrelated={fullpath='/mods/unrelated.zip',active=false,modData={tagid='FOREIGN'}}}
local untouched=mods.unrelated
local mounted,loaded,states=false,0,0
local messages,notifications={},{}
local M={}
local env={mods=mods,M=M,log=function(_,_,msg)messages[#messages+1]=msg end,
 dumps=function()return''end,deepcopy=deepcopy,
 FS={isMounted=function(_,path)assert(path==mods['hotw-0.4.1'].fullpath);return mounted end,
 unmount=function(_,path)assert(path==mods['hotw-0.4.1'].fullpath);mounted=false end},
 mountEntry=function(path)assert(path==mods['hotw-0.4.1'].fullpath);mounted=true end,
 _getModFsNotifFileList=function(name,change)assert(name=='hotw-0.4.1');return{{filename='/scripts/hotw/modScript.lua',type=change}}end,
 _getModScriptFiles=function(name)assert(name=='hotw-0.4.1');return{'/scripts/hotw/modScript.lua'}end,
 loadManualUnloadExtensions=function()end,
 stateChanged=function()states=states+1 end,
 extensions={hook=function(event,data)assert(data.modID=='HANDSONTHEWHEEL');notifications[#notifications+1]=event end}}
setmetatable(env,{__index=_G})
env._G={onFileChanged=function(files)assert(#files==1)end}
env.dofile=function(path)
 assert(path=='/scripts/hotw/modScript.lua')
 local run=assert(loadstring(bootstrap))
 setfenv(run,{setExtensionUnloadMode=function(name,mode)assert(name=='hotw' and mode=='manual')end,
 extensions={load=function(name)assert(name=='hotw');loaded=loaded+1 end}})
 return run()
end
for _,name in ipairs({'applyModInfo','getModNameFromID','activateMod','deactivateMod','activateModId','deactivateModId'})do
 local run=assert(loadstring(_G[name..'Source']..'\\nreturn '..name))
 setfenv(run,env);env[name]=run()
end
-- Old metadata produces exactly the reported error, before any bootstrap.
local legacy=deepcopy(metadata);legacy.tagid=nil
env.applyModInfo(mods['hotw-0.4.1'],'handsonthewheel',legacy)
env.activateModId('HANDSONTHEWHEEL')
assert(messages[1]=='mod not existing HANDSONTHEWHEEL' and loaded==0 and not mounted and states==0)

-- Fixed metadata resolves the UI ID to the ZIP name for both operations.
env.applyModInfo(mods['hotw-0.4.1'],'handsonthewheel',deepcopy(metadata))
assert(env.getModNameFromID('HANDSONTHEWHEEL')=='hotw-0.4.1')
assert(mods['hotw-0.4.1'].modData.icon=='/mod_info/HANDSONTHEWHEEL/icon.jpg')
for i=1,3 do
 env.activateModId('HANDSONTHEWHEEL')
 assert(mounted and mods['hotw-0.4.1'].active and loaded==i)
 env.deactivateModId('HANDSONTHEWHEEL')
 assert(not mounted and not mods['hotw-0.4.1'].active)
 assert(mods.unrelated==untouched and not untouched.active and untouched.modData.tagid=='FOREIGN')
end
assert(#messages==4) -- One original error plus three stock debug messages.
assert(states==6 and #notifications==6)
''')
version=info['version']
archive=root.parent/'Dist'/f'hotw-{version}.zip'
with ZipFile(archive) as z:
    assert json.loads(z.read('mod_info/handsonthewheel/info.json'))==info
    assert z.read('mod_info/handsonthewheel/icon.jpg').startswith(b'\xff\xd8')
print('PASS: old metadata reproduces HANDSONTHEWHEEL activation failure; fixed ZIP metadata resolves through stock activation/deactivation, executes only HOTW bootstrap and preserves other mod states.')
