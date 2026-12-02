# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Game update must not allocate detailed skeletons or periodically write reports."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
lua.execute('''
local function noop() end
local function stub(name,t) package.loaded['hotw/'..name]=t end
stub('previewRenderer',{diagnostics=function() return {} end})
stub('splitScreenDrivers',{module=function(_,name)return require(name)end})
stub('passengers',{})
stub('cameraPolicy',{})
stub('characterHub',{step=noop})
stub('hornSettings',{})
stub('handbrakeAnimation',{diagnostics=function()return {}end})
stub('wheelSettings',{})
stub('pedalSettings',{})
stub('leverSettings',{handbrake={state=function()return {}end}})
stub('uiSettings',{})
stub('sizeSettings',{state=function()return {}end})
stub('handGizmo',{})
stub('supportLink',{})
stub('characters',{})
stub('characterColors',{step=function() end})
stub('animatedActor',{isDrawing=function() return true end,diagnostics=function() return {actorAlive=true} end})
stub('fullBodyRenderer',{isDrawing=function() return true end,diagnostics=function() error('Detailed report in ordinary update') end})
steps,writes=0,0
stub('pedalGeometry',{step=function() steps=steps+1 end})
function jsonWriteFile() writes=writes+1 end
''')
lua.globals().mod=lua.execute((root/'mod/lua/ge/extensions/hotw.lua').read_text(encoding='utf-8'))
lua.execute('''
for i=1,12000 do mod.onUpdate(.01) end
assert(steps==0,'Ordinary updates ran automatic pedal discovery')
assert(writes==0,'Ordinary updates wrote diagnostic files')
mod.writeRenderDiagnostics()
assert(writes==1,'An explicit diagnostic request must still work')
package.loaded['hotw/characterColors']={state=function() return 'fresh state' end,apply=function() return 'fresh apply' end}
assert(mod.getCharacterColors()=='fresh state' and mod.applyCharacterColor()=='fresh apply','Color APIs retained a stale module after reload')
local snapshots=0
for _,name in ipairs({'wheelSettings','pedalSettings','leverSettings','uiSettings'})do
 package.loaded['hotw/'..name].state=function()snapshots=snapshots+1;return {available=true}end
end
package.loaded['hotw/characters'].current=function()return {id='test',name='Test',author='Tester'}end
package.loaded['hotw/characterColors'].state=function()return {values={clothing={},skin={}}}end
package.loaded['hotw/characterColors'].step=function()end
package.loaded['hotw/shiftAnimation']={diagnostics=function()return {stage='hold'}end}
for i=1,100 do mod.onUpdate(.01)end
assert(snapshots==0,'Expanded values ran outside a Debug request')
local values=mod.getDebugValues()
assert(snapshots==4 and values.character.author=='Tester'and values.colors.clothing and values.shift.stage=='hold','Incomplete current-values snapshot')
assert(writes==1,'Debug snapshot wrote reports to disk')
''')
print('PASS: 120 simulated seconds with no periodic report writes or detailed pose reporting; explicit capture works.')
