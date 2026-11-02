# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Native occupant suppression is reversible, driver-only and cached."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime()
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
lua.execute('''
local current=1
local alpha={head=.8,torso=1,passenger=1,other=1}
local vehicle={getID=function() return current end,getMeshAlpha=function(_,name) return alpha[name] end,
  setMeshAlpha=function(_,value,name) alpha[name]=value end}
be={getObjectByID=function(_,id) if id==current then return vehicle end end}
local calls=0
local presenceCalls=0
local nativeEnabled=true
settings={getValue=function() return nativeEnabled end}
gameplay_seatOccupants={getPlayerPresence=function() presenceCalls=presenceCalls+1;return {vehicleId=current,seatId='FR'} end,
  getSeats=function() calls=calls+1;return {{isDriver=true,seatId='FR',partPath='/right/occupant'},
    {isDriver=false,seatId='FL',partPath='/left/occupant'}} end}
local data={props={{mesh='head',originalMesh='character_head',partPath='/right/occupant'},
  {mesh='passenger',originalMesh='character_head',partPath='/left/occupant'}},
  flexbodies={{mesh='torso',originalMesh='character_torso',partPath='/right/occupant'},
    {mesh='other',partPath='/right/occupant'}}}
local driver=require('hotw/officialDriver')
for i=1,1000 do driver.update(vehicle,data,true) end
assert(calls==1 and presenceCalls==1 and alpha.head==0 and alpha.torso==0)
assert(alpha.passenger==1 and alpha.other==1)
-- Native seat/camera synchronization may re-show meshes. Suppress it again.
alpha.head=.6;driver.update(vehicle,data,true);assert(alpha.head==0)
driver.restore();assert(alpha.head==.6 and alpha.torso==1)
driver.update(vehicle,data,true);driver.update(vehicle,data,false)
assert(alpha.head==.6 and alpha.torso==1)
-- Respect native disabled occupants and later visibility changes.
alpha.head=0;driver.update(vehicle,data,true);alpha.torso=.3
driver.restore();assert(alpha.head==0 and alpha.torso==.3)
driver.update(vehicle,data,true);nativeEnabled=false;driver.restore()
assert(alpha.head==0 and alpha.torso==0,'Global native visibility preference was ignored')
nativeEnabled=true
local refreshed=0
gameplay_seatOccupants.onCameraChanged=function(player,cam,id)
 assert(player==0 and id==current);refreshed=refreshed+1
 alpha.head=nativeEnabled and 1 or 0;alpha.torso=nativeEnabled and 1 or 0
end
alpha.head=0;alpha.torso=0;driver.update(vehicle,data,true);driver.restore()
assert(alpha.head==1 and alpha.torso==1 and refreshed==1,'Zero-alpha snapshot was not refreshed')
driver.restore();assert(refreshed==1,'Native visibility refreshed every hidden frame')
driver.update(vehicle,data,true);nativeEnabled=false;driver.restore()
assert(alpha.head==0 and alpha.torso==0,'Global disabled preference ignored during refresh')
nativeEnabled=true
driver.update(vehicle,data,true);current=2;driver.restore() -- destroyed owner
gameplay_seatOccupants=nil;driver.update(vehicle,data,true) -- 0.39
''')
print('PASS: only the driver is hidden, native sync is handled, visibility restores, no per-frame seat scan, older games remain supported.')
