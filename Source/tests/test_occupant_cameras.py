# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Only occupied HOTW passenger seats join the native camera cycle."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime()
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
lua.execute('''
local active='occupant.FL';local notices,switches=0,0
local cameras={['occupant.FL']={hidden=false},['occupant.FR']={hidden=false},['occupant.RL']={hidden=false},['occupant.RR']={hidden=false},orbit={hidden=false},other_mod={hidden=true}}
core_camera={getActiveCamName=function()return active end,getCameraDataById=function(id)assert(id==1);return cameras end,
 setByName=function(player,name)assert(player==0);active=name;switches=switches+1;for k,c in pairs(cameras)do if k:find('^occupant%.')then c.hidden=false end end end,
 notifyUI=function()notices=notices+1 end}
be={getPlayerVehicleID=function()return 1 end}
gameplay_seatOccupants={getPlayerPresence=function()return {vehicleId=1,seatId='FL'}end,onCameraChanged=function()for k,c in pairs(cameras)do if k:find('^occupant%.')then c.hidden=k~='occupant.FL'end end end}
local p=require('hotw/cameraPolicy')
local seats={{id='FL',driver=true},{id='FR'},{id='RL'},{id='RR'}}
local enabled={FL=true,FR=true}
p.updateOccupants(1,seats,enabled)
assert(not cameras['occupant.FL'].hidden and not cameras['occupant.FR'].hidden and cameras['occupant.RL'].hidden and cameras['occupant.RR'].hidden)
local before=notices;for i=1,180 do p.updateOccupants(1,seats,enabled)end
assert(notices==before and switches==0,'Unchanged cameras repeatedly notified UI or moved the view')
enabled.RL=true;p.updateOccupants(1,seats,enabled);assert(not cameras['occupant.RL'].hidden)
active='occupant.FR';enabled.FR=false;p.updateOccupants(1,seats,enabled)
assert(active=='occupant.FL'and cameras['occupant.FR'].hidden and not cameras['occupant.RL'].hidden,'Removing selected passenger did not fall back to driver')
assert(cameras.other_mod.hidden and not cameras.orbit.hidden,'Unrelated camera changed')
p.clearOccupants();assert(not cameras['occupant.FL'].hidden and cameras['occupant.FR'].hidden and cameras['occupant.RL'].hidden,'Native seated-camera rules not restored')
''')
print('PASS: occupied-only passenger cameras, stable updates, active-seat removal fallback, unrelated cameras and native restoration.')
