# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Native seat registrations have bounded calls and explicit HOTW ownership."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime()
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
lua.execute('''
local seats={{seatId='FL',occupied=true,occupantType='player'},{seatId='FR',occupied=false},
{seatId='RL',occupied=true,occupantType='dummy',weight=70,color='existing'}}
local created,cleared,reads=0,0,0
gameplay_seatOccupants={getSeats=function()reads=reads+1;return seats end,
setDummyOccupant=function(id,name)
 assert(id==1 and name=='FR');created=created+1
 seats[2].occupied=true;seats[2].occupantType='dummy';seats[2].weight=89;seats[2].color='owned';return true
end,
clearDummyOccupant=function(id,name)
 assert(id==1 and name=='FR','Touched another seat');cleared=cleared+1
 seats[2].occupied=false;seats[2].occupantType=nil;return true
end}
local vehicle={getID=function()return 1 end}
local p=require('hotw/passengerOccupants')
for i=1,120 do p.ensure(vehicle,{id='FR'})end
assert(created==1 and reads==2,'Native seat discovery or creation repeated every frame')
p.ensure(vehicle,{id='RL'});p.ensure(vehicle,{id='FL'});p.clear()
assert(cleared==1 and seats[1].occupantType=='player'and seats[3].weight==70,'Pre-existing occupant changed')
p.ensure(vehicle,{id='FR'});seats[2].weight=95;p.clear()
assert(cleared==1 and seats[2].weight==95,'User-modified occupant was deleted')
seats[2].occupied=false;p.ensure(vehicle,{id='FR'})
seats[2].occupantType='player';p.refresh(1,seats);p.clear()
assert(cleared==1 and seats[2].occupantType=='player','Real player was removed')
seats[2].occupied=false;p.ensure(vehicle,{id='FR'});p.clear(1)
assert(cleared==2 and seats[3].color=='existing','Owned dummy cleanup failed')
-- A player-owned seat is cached without writes; reservations cannot cause a
-- repeated failed native request or throw out the HOTW passenger.
seats[2].occupied=true;seats[2].occupantType='player';local before=reads
for i=1,120 do p.ensure(vehicle,{id='FR'})end
assert(reads==before+1,'Player seat scanned every frame');p.clear()
seats[2].occupied=false;local attempts=0
gameplay_seatOccupants.setDummyOccupant=function()attempts=attempts+1;return false,'reserved'end
for i=1,120 do p.ensure(vehicle,{id='FR'})end
assert(attempts==1,'Reserved seat retried every frame');p.clear()
p.ensure(vehicle,{id='legacy',legacy=true});assert(attempts==1,'Legacy seat attempted native registration')
gameplay_seatOccupants=nil;p.ensure(vehicle,{id='FR'});p.clear()
''')
print('PASS: one owned native registration per HOTW seat; cached discovery, existing dummies/players and user changes preserved; removal/disable cleanup and legacy fallback.')
