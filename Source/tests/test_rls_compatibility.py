# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Reproduce the RLS empty-slot crash using the installed native JBeam reader."""
from pathlib import Path
from zipfile import ZipFile
import argparse
import re
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'tools/vendor'))
from lupa.luajit21 import LuaRuntime

parser = argparse.ArgumentParser()
parser.add_argument('--game-root', type=Path, default=Path('G:/SteamLibrary/steamapps/common/BeamNG.drive'))
parser.add_argument('--rls-archive', type=Path, default=Path('G:/SteamLibrary/steamapps/userfolder/BeamNG.drive/current/mods/rls_career_overhaul_v2.8.0.zip'))
args = parser.parse_args()
native_source = (args.game_root / 'lua/common/jbeam/io.lua').read_text(encoding='utf-8-sig')
with ZipFile(args.rls_archive) as archive:
    name = next(n for n in archive.namelist() if n.endswith('overhaul/vehicles/adjustableWastegate.lua'))
    rls_source = archive.read(name).decode('utf-8-sig')
wrapper = re.search(r'local function hookedGetPart\(ioCtx, partName\).*?\nend', rls_source, re.S)
assert wrapper, 'RLS getPart hook changed; review this test against the installed version'

lua = LuaRuntime(unpack_returned_tuples=True)
lua.execute("package.path=.....'/?.lua;'..package.path", str(root / 'mod/lua/common').replace('\\', '/'))
lua.execute('''
function deepcopy(t)
  if type(t)~='table' then return t end
  local out={} for k,v in pairs(t)do out[k]=deepcopy(v)end return out
end
function profilerPushEvent()end
function profilerPopEvent()end
function log()end
function tableContains(t,value)for _,v in ipairs(t)do if v==value then return true end end return false end
table.new=function()return{}end
package.loaded['jbeam/utils']={stringBufferEncode=deepcopy,stringBufferDecode=deepcopy}
package.loaded['jbeam/tableSchema']={}
local files={
 ['/vehicles/scintilla/test.jbeam']={scintilla_chassis={slotType='scintilla_chassis',information={name='Chassis'}}},
 ['/vehicles/common/test.jbeam']={common_part={slotType='common',information={name='Common'}}},
 ['/vehicles/othermod/test.jbeam']={other_mod_part={slotType='other',information={name='Other mod'}}}
}
function jsonReadFile(path)return deepcopy(files[path])end
FS={findFiles=function(_,directory)
  local path=directory..'test.jbeam'
  return files[path]and{path}or{}
end}
package.loaded['hotw/animatedActor']={}
package.loaded['hotw/fullBodyRenderer']={}
package.loaded['hotw/shifterTarget']={prepare=function()end}
materialsLoaded=0
function loadJsonMaterialsFile(path)assert(path=='/hotw/main.materials.json');materialsLoaded=materialsLoaded+1 end
''')
lua.globals().nativeIO = lua.execute(native_source)
lua.globals().rlsGetPart = lua.execute('''
local previousGetPart=nativeIO.getPart
local function injectSlot(name,part,filename)
  assert(name and part and filename)
  part.rlsHookRan=true
end
''' + wrapper.group(0) + '\nreturn hookedGetPart')
lua.globals().preview = lua.execute((root / 'mod/lua/common/hotw/previewRenderer.lua').read_text())
lua.execute('''
-- Reproduce the original bug, including RLS's pass-through to native getPart.
local dirs={'/vehicles/scintilla/','/vehicles/common/','/vehicles/othermod/'}
local broken=nativeIO.startLoading(dirs)
table.insert(dirs,'/hotw/')
local ok,err=pcall(rlsGetPart,broken,'')
assert(not ok and tostring(err):find('attempt to index a nil value',1,true),'Original crash was not reproduced')

-- The loader aliases directoriesLoaded to the context's preloadedDirs.
for attempt=1,4 do
  local directories={'/vehicles/scintilla/','/vehicles/common/','/vehicles/othermod/'}
  local context=nativeIO.startLoading(directories)
  local wheel={mesh='scintilla_steer',func='steering',rotation={x=0,y=1,z=0}}
  local vehicle={directoriesLoaded=directories,props={[0]=wheel}}
  preview.inject(nil,attempt,vehicle)
  assert(vehicle.directoriesLoaded~=context.preloadedDirs,'Lists still alias')
  assert(#context.preloadedDirs==3 and #directories==3,'HOTW polluted the native/third-party context')
  assert(#vehicle.directoriesLoaded==4 and vehicle.directoriesLoaded[4]=='/hotw/','Native mesh loader cannot find HOTW anchor')
  for i=1,3 do assert(vehicle.directoriesLoaded[i]==directories[i],'Third-party path/order lost')end
  assert(vehicle.props[1].mesh=='hotw_arms_prop' and vehicle.props[2].hotwReplaySignal==1)
  local meshPaths=vehicle.directoriesLoaded
  preview.inject(nil,attempt,vehicle)
  assert(vehicle.directoriesLoaded==meshPaths and #meshPaths==4 and vehicle.props[3].hotwHornSignal==1 and vehicle.props[4]==nil,'Duplicate injection')
  for _,name in ipairs({'','missing_part','skin_interior'})do
    assert(rlsGetPart(context,name)==nil,'Empty/missing slot should resolve to no part')
  end
  assert(rlsGetPart(context,nil)==nil)
  for _,name in ipairs({'scintilla_chassis','common_part','other_mod_part'})do
    local part,filename=rlsGetPart(context,name)
    assert(part.partName==name and part.rlsHookRan and filename,'Native lookup/RLS hook lost')
  end
  local available=nativeIO.getAvailableParts(context)
  assert(available.scintilla_chassis and available.common_part and available.other_mod_part)
  nativeIO.finishLoading()
end
local noWheel={directoriesLoaded={'/vehicles/scintilla/'}}
local original=noWheel.directoriesLoaded
preview.inject(nil,10,noWheel)
assert(noWheel.directoriesLoaded==original and #original==1)
local existing={directoriesLoaded={'/vehicles/scintilla/','/hotw/'},props={[0]={mesh='scintilla_steer',func='steering'}}}
preview.inject(nil,11,existing)
assert(#existing.directoriesLoaded==2,'Existing mesh path duplicated')
''')
print('PASS: original RLS crash reproduced; fixed injection preserves native JBeam contexts, empty/missing slots, real parts, third-party hooks/paths, mesh anchors and replay signals across repeated reloads.')
