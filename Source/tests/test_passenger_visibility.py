# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Empty native seats, explicit official occupants and local-player restoration."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime()
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
lua.execute('''
local seats={{seatId='FL',isDriver=true,occupied=true,occupantType='player',player=0,weight=89},
 {seatId='FR',occupied=false},{seatId='RL',occupied=true,occupantType='player',player=1},
 {seatId='RR',occupied=true,occupantType='dummy',weight=70,color='manual'}}
local presence={vehicleId=1,seatId='FL',permissionMode='driver'}
local reads,created,cleared,unseated,reseated=0,0,0,0,0
local currentId,walking=1,false
local driver
local function seat(name)for _,s in ipairs(seats)do if s.seatId==name then return s end end end
local function changed()if driver then driver.invalidate();require('hotw/passengerOccupants').refresh(1,seats)end end
local function empty(s)s.occupied=false;s.occupantType=nil;s.player=nil;s.weight=nil;s.color=nil end
be={getPlayerVehicleID=function()return currentId end}
gameplay_walk={isWalking=function()return walking end}
gameplay_seatOccupants={getSeats=function()reads=reads+1;return seats end,
 getPlayerPresence=function()return presence end,
 requestUnseatedPresence=function(player,id,mode)
  assert(player==0 and id==1 and mode=='driver','Driving permission changed')
  empty(seat(presence.seatId));presence={vehicleId=id,permissionMode=mode,permissionOverride=mode};unseated=unseated+1;changed();return true
 end,
 requestEnterSeat=function(id,name,player,override)
  assert(id==1 and name=='FL'and player==0 and override==nil)
  local s=seat(name);assert(not s.occupied,'Reseating overwrote another occupant')
  s.occupied=true;s.occupantType='player';s.player=0;presence={vehicleId=id,seatId=name,permissionMode='driver'};reseated=reseated+1;changed();return true
 end,
 setDummyOccupant=function(id,name)
  local s=seat(name);assert(id==1 and not s.occupied,'Dummy replaced a native player')
  s.occupied=true;s.occupantType='dummy';s.weight=89;s.color='owned';created=created+1;return true
 end,
 clearDummyOccupant=function(id,name)
  local s=seat(name);assert(id==1 and s.occupantType=='dummy','Cleared a native player')
  empty(s);cleared=cleared+1;return true
 end}
local overrideCalls=0;local override
gameplay_seatOccupants.setVehicleOccupantsEnabledOverride=function(id,value)assert(id==1);overrideCalls=overrideCalls+1;override=value;return true end
local p=require('hotw/passengerOccupants');driver=require('hotw/officialDriver')
local viewWrites=0;local views={}
local vehicle={getID=function()return 1 end,setMeshHiddenInRenderView=function(_,mesh,view,hidden)assert(mesh=='nativeHead'and view>=0 and view<8);viewWrites=viewWrites+1;views[view]=hidden end}
be.getObjectByID=function(_,id)if id==1 then return vehicle end end
local data={props={{mesh='nativeHead',originalMesh='character_head',partPath='nativeFL'},{mesh='foreign',originalMesh='another_mod',partPath='nativeFL'}}}
seats[1].partPath='nativeFL'
driver.update(vehicle,data,true,false)
p.update(vehicle,{id='FR'},false);p.update(vehicle,{id='RL'},false);p.update(vehicle,{id='RR'},false)
assert(unseated==1 and not presence.seatId and presence.permissionMode=='driver')
assert(not seats[1].occupied and not seats[2].occupied and not seats[4].occupied and seats[3].player==1)
assert(viewWrites==8 and views[0]==true and views[7]==true,'Empty native mesh not excluded from all render views')
local bounded=reads
for i=1,180 do driver.update(vehicle,data,true,false);p.update(vehicle,{id='FR'},false)end
assert(reads==bounded and created==0 and unseated==1 and viewWrites==8,'Empty policy scans/writes native seats every frame')
p.cameraChanged();assert(viewWrites==16 and views[0],'Camera transition did not retain native exclusion')
driver.update(vehicle,data,true,true);p.update(vehicle,{id='FR'},true)
assert(seats[1].occupantType=='dummy'and seats[2].occupantType=='dummy'and created==2)
assert(not presence.seatId and presence.permissionMode=='driver','Official display changed control presence')
driver.update(vehicle,data,true,false);p.update(vehicle,{id='FR'},false)
assert(not seats[1].occupied and not seats[2].occupied and seats[3].player==1)
-- A dummy placed manually while the policy is active is removed on a native
-- occupancy refresh; no other participant can be removed by that operation.
gameplay_seatOccupants.setDummyOccupant(1,'FR');p.refresh(1,seats);p.update(vehicle,{id='FR'},false)
assert(not seats[2].occupied and seats[3].player==1)
driver.restore();assert(reseated==1 and presence.seatId=='FL'and seats[1].player==0)
-- Leaving on foot never silently puts player 0 back inside the old vehicle.
driver.update(vehicle,data,true,false);walking=true;currentId=99;presence={vehicleId=99,permissionMode='unrestricted'}
driver.restore();assert(reseated==1 and seats[3].player==1)
local calls=overrideCalls
for i=1,180 do p.setEnabled(vehicle,false)end
assert(override==false and overrideCalls==calls+1,'Native visibility override rewritten every frame')
p.invalidate();p.setEnabled(vehicle,false);assert(override==false and overrideCalls==calls+3,'Replay did not refresh only the managed vehicle')
p.clear();assert(override==nil,'Native visibility override was not released')
assert(driver.enforce==nil,'Old per-frame mesh suppression remains')
''')
print('PASS: empty native seats by default, explicit official dummies, cached native calls, retained driving permission, player protection, disable restoration and walking cleanup.')
