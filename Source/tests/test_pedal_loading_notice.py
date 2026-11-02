# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Discovery toast precedes file enumeration, closes on finish/clear, no cache spam."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
lua.execute('''
local events={};local files={['/vehicles/test/pedals.dae']='custom_pad'}
guihooks={trigger=function(name,value) events[#events+1]={name=name,value=value} end}
FS={findFiles=function(_,_,ext)
 assert(events[#events].name=='toastrMsg','Loading notice must precede expensive enumeration')
 return ext=='*.dae' and {'/vehicles/test/pedals.dae'} or {}
end}
io.open=function(path) return files[path] and {read=function() return files[path] end,close=function() end} end
package.loaded['hotw/rigCache']={cleanPedals=function() end}
local geometry=require('hotw/pedalGeometry')
geometry.measure=function(raw,wanted) return {custom_pad={position={0,0,-.2},normal={0,1,0},forward={0,0,1}}} end
local data={vehicleDirectory='/vehicles/test/'}
local contacts=geometry.request(data,{custom_pad=true})
assert(#events==1 and events[1].value.label=='hotw-pedal-loading' and events[1].value.config.timeOut==0)
assert(events[1].value.msg:find('FPS',1,true))
geometry.step();assert(contacts.custom_pad and events[2].name=='toastrClose')
geometry.request(data,{custom_pad=true});for i=1,100 do geometry.step() end
assert(#events==2,'Cached reset repeated the notification')
geometry.request(data,{missing_pad=true});geometry.step();geometry.step();geometry.step()
assert(#events==4 and events[4].name=='toastrClose','Exhausted search left its toast open')
geometry.request({vehicleDirectory='/vehicles/other/'},{custom_pad=true});geometry.clear()
assert(#events==6 and events[6].name=='toastrClose','Clearing the mod left its toast open')
''')
print('PASS: automatic discovery notice before enumeration, completion/exhaustion/clear and silent cache reuse.')
