# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Native map ownership, exact binding layout, and lost-UI cleanup."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
lua.execute('''
bindings,pushes,pops={},0,0
local map={bind=function(self,...)bindings[#bindings+1]={...}end,push=function()pushes=pushes+1 end,pop=function()pops=pops+1 end,clear=function()bindings={}end}
scenetree={findObject=function()return nil end}
function ActionMap(name)map.name=name;return map end
function rebuildDrivingBindings()
 -- Match core_input_bindings.notifyGE, including its editor-map exclusion.
 if map.name:sub(-9)=='ActionMap'then map:clear()end
end
function ActionMapCommandContext()return {}end
COMMAND_CONTEXT_TLUA=7
''')
lua.globals().mod=lua.execute((root/'mod/lua/common/hotw/tabInput.lua').read_text())
lua.execute('''
assert(not mod.setEnabled(false).active and pushes==0 and pops==0)
assert(mod.setEnabled(true).active and pushes==1 and #bindings==2)
for i,b in ipairs(bindings)do
 assert(#b==27 and b[1]=='keyboard0'and b[3]==(i==1 and 'q'or'e'))
 assert(b[20]==true and b[22]==false and b[27].type==7)
 assert(b[21]:find("HotwTabInput",1,true))
end
mod.step(2);mod.setEnabled(true);mod.step(2)
assert(pushes==1 and pops==0,'Heartbeat rebound/pushed or failed to renew')
mod.step(1.01);assert(pops==1,'Lost UI did not release the keyboard')
mod.setEnabled(true);assert(pushes==2 and #bindings==2,'Reopen rebound unnecessarily')
mod.setEnabled(false);mod.setEnabled(false);assert(pops==2,'Duplicate pop')
for cycle=1,3 do
 rebuildDrivingBindings()
 assert(#bindings==2,'Driving binding rebuild erased mod navigation')
 mod.setEnabled(true);assert(mod.isEnabled())
 mod.setEnabled(false);assert(not mod.isEnabled())
end
local callbacks={};local list={'otherGuard'}
local manager={addGuard=function(k,fn)callbacks[k]=fn end,removeGuard=function(k)callbacks[k]=nil end}
package.loaded['ge/extensions/ui/router/managers/guardManager']=manager
extensions={ui_router={getCurrent=function()return {resolved={exitGuards=list}}end}}
local warned=0;guihooks={trigger=function(event)assert(event=='HotwEditorExitBlocked');warned=warned+1 end}
mod.setEnabled(true,true)
assert(#list==2 and not callbacks.hotwCalibrationEditing()and warned==1,'Editor route exit was not blocked')
mod.setEnabled(false,true);assert(#list==2,'Text entry released editor protection')
mod.step(3.01);assert(#list==1 and list[1]=='otherGuard'and not callbacks.hotwCalibrationEditing,'Lost UI leaked an exit guard')
mod.setEnabled(true,true);mod.setEnabled(false)
assert(#list==1 and not callbacks.hotwCalibrationEditing,'Close left a global navigation guard')
''')
print('PASS: native Q/E bindings, single owned action map, heartbeat renewal, explicit release and lost-UI timeout.')
