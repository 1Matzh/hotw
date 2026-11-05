# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Replace only the native meshes of seats actually rendered by HOTW."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime()
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
lua.execute('''
local alpha={driver=.8,head=.7,torso=1,otherHead=.9,seat=1,foreign=1}
local vehicle={getID=function()return 1 end,getMeshAlpha=function(_,mesh)return alpha[mesh]end,
setMeshAlpha=function(_,a,mesh)assert(mesh=='head'or mesh=='torso'or mesh=='otherHead');alpha[mesh]=a end}
be={getObjectByID=function(_,id)if id==1 then return vehicle end end}
local enabled=true
settings={getValue=function()return enabled end}
gameplay_seatOccupants={getPlayerPresence=function()return {vehicleId=1}end,
onCameraChanged=function()alpha.head=enabled and .7 or 0;alpha.torso=enabled and 1 or 0;alpha.otherHead=enabled and .9 or 0 end}
local data={props={{mesh='driver',originalMesh='character_head',partPath='driver'},
{mesh='head',originalMesh='character_head',partPath='FR'},{mesh='otherHead',originalMesh='character_head',partPath='RR'},
{mesh='seat',originalMesh='seat',partPath='FR'},{mesh='foreign',originalMesh='another_mod',partPath='FR'}},
flexbodies={{mesh='torso',originalMesh='character_torso',partPath='FR'}}}
local v=require('hotw/passengerVisibility')
local seat={id='FR',partPath='FR'};local rear={id='RR',partPath='RR'}
for i=1,120 do v.update(vehicle,data,seat,true)end
assert(alpha.head==0 and alpha.torso==0 and alpha.driver==.8 and alpha.otherHead==.9 and alpha.seat==1 and alpha.foreign==1)
alpha.head=.5;v.update(vehicle,data,seat,true);assert(alpha.head==0)
v.update(vehicle,data,rear,true);v.restore(1,'FR')
assert(alpha.head==.7 and alpha.torso==1 and alpha.otherHead==0,'Restoring one seat re-showed another replacement')
v.clear();assert(alpha.otherHead==.9)
v.update(vehicle,data,seat,true);enabled=false;v.clear()
assert(alpha.head==0 and alpha.torso==0,'Native occupant preference ignored')
enabled=true;v.update(vehicle,data,seat,true);v.update(vehicle,data,seat,false)
assert(alpha.head==.7 and alpha.torso==1,'Native character did not return on removal')
v.clear();assert(alpha.driver==.8 and alpha.seat==1 and alpha.foreign==1)
''')
print('PASS: per-seat native mesh suppression, native resync, overlapping seats, removal/disable restore, global visibility and unrelated meshes preserved.')
