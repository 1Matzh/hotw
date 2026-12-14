# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Audit bulk-unmount ordering with actual local BeamNG/RLS function bodies."""
from pathlib import Path
from zipfile import ZipFile
import re,sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
game=Path('G:/SteamLibrary/steamapps/common/BeamNG.drive')
rls=Path('G:/SteamLibrary/steamapps/userfolder/BeamNG.drive/current/mods/rls_career_overhaul_v2.8.0.zip')
if not rls.is_file():
    rls=next(rls.parent.rglob(rls.name),rls)

def function(source,name):
    result=re.search(r'local function '+name+r'\([^\n]*\).*?\nend',source,re.S)
    assert result,name
    return result.group(0)

native=(game/'lua/ge/extensions/core/modmanager.lua').read_text()
with ZipFile(rls) as z:
    def read(suffix):return z.read(next(n for n in z.namelist() if n.endswith(suffix))).decode('utf-8-sig')
    owner=read('/overhaul/lib/ui/ownerCatalog.lua')
    routes=read('/overhaul/ui/routes.lua')
    assert 'gameplay/overhaul/ui/coreRouteOwners.json' in z.namelist()

lua=LuaRuntime(unpack_returned_tuples=True)
lua.globals().ownerSource=function(owner,'coreRouteOwners')
lua.globals().refreshSource=function(routes,'refreshDeclarations')
lua.globals().deactivateSource=function(native,'deactivateMod')
lua.globals().deactivateAllSource=function(native,'deactivateAllMods')
lua.globals().deactivationHook=re.search(r'M.onModDeactivated = function\(modData\).*?\nend',routes,re.S).group(0)
lua.execute('''
function deepcopy(t)if type(t)~='table'then return t end local out={}for k,v in pairs(t)do out[k]=deepcopy(v)end return out end
function arrayConcat(a,b)for _,v in ipairs(b or{})do a[#a+1]=v end return a end
function log()end
local ownerCode="local function reserveStockTree()end\\n"..ownerSource.."\\nreturn coreRouteOwners"
package.preload['ge/extensions/ui/router/routes/career']=function()return{Children={}}end
local coreOwners=assert(loadstring(ownerCode))()
for _,withHotw in ipairs({false,true})do
  local mounted=true
  local reads,unmounts,removes=0,0,0
  function jsonReadFile(path)
    assert(path=='/gameplay/overhaul/ui/coreRouteOwners.json');reads=reads+1
    if mounted then return{['overhaul.test']='rls'}end
  end
  local M={}
  local mods={unrelated={fullpath='/mods/unrelated.zip'}}
  if withHotw then mods.hotw={fullpath='/mods/hotw-0.4.1.zip'}end
  local FS={isMounted=function()return mounted end,
    unmountList=function()mounted=false;unmounts=unmounts+1;return true end,
    unmount=function()error('Bulk unmount already completed')end,
    removeFile=function()removes=removes+1;error('No file deletion is allowed')end}
  local ownerCatalog={scan=function()return coreOwners('/gameplay/overhaul/ui/coreRouteOwners.json')end}
  local declarations={}
  local routeContext={registered={entry=true},ENTRY_SOURCE_ID='entry',declarations=declarations,
    ownerCatalog=ownerCatalog,buildEntryRoutes=function()return{}end,entryRouteNames={},
    callManager=function()return true end,rememberEntryNames=function()end,
    guihooks={trigger=function()end},OWNERS_EVENT='rls',M={},
    modIdentity={isOwnMod=function()return false end}}
  setmetatable(routeContext,{__index=_G})
  local refresh=assert(loadstring(refreshSource..'\\nreturn refreshDeclarations'))
  setfenv(refresh,routeContext);routeContext.refreshDeclarations=refresh()
  local hook=assert(loadstring(deactivationHook..'\\nreturn M.onModDeactivated'))
  setfenv(hook,routeContext);local rlsHook=hook()
  local env={M=M,mods=mods,FS=FS,extensions={hook=function(_,data)return rlsHook(data)end},
    _getModFsNotifFileList=function()return{}end,stateChanged=function()end}
  setmetatable(env,{__index=_G})
  local load=assert(loadstring(deactivateSource..'\\nreturn deactivateMod'))
  setfenv(load,env);M.deactivateMod=load()
  load=assert(loadstring(deactivateAllSource..'\\nreturn deactivateAllMods'))
  setfenv(load,env);local deactivateAll=load()
  assert(type(coreOwners('/gameplay/overhaul/ui/coreRouteOwners.json'))=='table')
  local ok,err=pcall(deactivateAll)
  assert(not ok and tostring(err):find('core route ownership data is missing',1,true))
  assert(unmounts==1 and reads==2 and removes==0)
end
''')

# Verify that distribution content cannot shadow RLS or stock namespaces.
allowed=('hotw/','lua/common/hotw/','lua/vehicle/extensions/hotw/',
         'mod_info/handsonthewheel/','scripts/hotw/','ui/ui-vue/mods/hotw/',
         'shaders/common/postFx/hotw/')
owned_files={'lua/ge/extensions/hotw.lua','vehicles/common/passengers/hotw_native_occupant_empty.dae'}
with ZipFile(root.parent/'Dist/hotw-100.zip') as z:
    for n in z.namelist():
        assert n in owned_files or n.startswith(allowed),n
        assert '..' not in n.split('/') and not n.startswith('/'),n
print('PASS: RLS bulk-disable error reproduced with and WITHOUT HOTW; native unmount hides the RLS JSON before callbacks, with no file deletion. HOTW ZIP uses only private namespaces.')

# Cleanup must reject foreign scan results, even with a matching basename.
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
lua.execute('''
local name='hotw-color-default-skin-1-c-0-500-1000.png'
local removed={}
local protected={
 '/gameplay/overhaul/ui/coreRouteOwners.json',
 '/temp/other-mod/'..name,
 '/temp/hotw/appearance/../other-mod/'..name,
 '/temp/hotw/appearance/nested/'..name,
 '/settings/hotw/character.json',
 '/temp/hotw/appearance/notes.txt'}
FS={findFiles=function(_,folder)
  local files={folder..name};for _,p in ipairs(protected)do files[#files+1]=p end return files
end,removeFile=function(_,path)removed[path]=true end}
function jsonReadFile(path)
  if path=='/hotw/characterColors.json'then return {schema=1,characters={default={}}}end
end
local colors=require('hotw/characterColors')
colors.attach({id='default'})
removed={}
colors.detach()
assert(removed['/temp/hotw/appearance/'..name] and removed['/temp/temp/hotw/appearance/'..name])
for _,p in ipairs(protected)do assert(not removed[p],'Unowned cleanup path: '..p)end
''')
print('PASS: texture cleanup removes only directly owned generated files; foreign, traversal, nested paths, preferences and RLS data are preserved.')
