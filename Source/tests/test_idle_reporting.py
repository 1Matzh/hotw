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
stub('wheelSettings',{})
stub('pedalSettings',{})
stub('uiSettings',{})
stub('handGizmo',{})
stub('supportLink',{})
stub('characters',{})
stub('characterColors',{step=function() end})
stub('animatedActor',{isDrawing=function() return true end,diagnostics=function() return {actorAlive=true} end})
stub('fullBodyRenderer',{isDrawing=function() return true end,diagnostics=function() error('Detailed report in ordinary update') end})
steps,warnings,writes=0,0,0
stub('pedalGeometry',{step=function() steps=steps+1 end})
stub('motionBlurWarning',{update=function() warnings=warnings+1 end})
function jsonWriteFile() writes=writes+1 end
''')
lua.globals().mod=lua.execute((root/'mod/lua/ge/extensions/hotw.lua').read_text(encoding='utf-8'))
lua.execute('''
for i=1,12000 do mod.onUpdate(.01) end
assert(steps==0,'Ordinary updates ran automatic pedal discovery')
assert(warnings>100 and writes==0,'Ordinary updates wrote diagnostic files')
mod.writeRenderDiagnostics()
assert(writes==1,'An explicit diagnostic request must still work')
package.loaded['hotw/characterColors']={state=function() return 'fresh state' end,apply=function() return 'fresh apply' end}
assert(mod.getCharacterColors()=='fresh state' and mod.applyCharacterColor()=='fresh apply','Color APIs retained a stale module after reload')
''')
print('PASS: 120 simulated seconds with no periodic report writes or detailed pose reporting; explicit capture works.')
