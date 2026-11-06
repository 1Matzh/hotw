# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Legacy seat cages, cabin-bound benches and missing/removed seat geometry."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime()
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
lua.execute(Path('G:/SteamLibrary/steamapps/common/BeamNG.drive/lua/common/mathlib.lua').read_text(encoding='utf-8'))
lua.execute('''
local legacy=require('hotw/legacySeats')
local bindings=require('hotw/seatBindings')
local data={nodes={},flexbodies={},groups={seat_FL=1,seat_FR=2,floor=3},cameraRefNodes={driver={ref=1}}}
local points={{.2,0,.5},{.7,0,.5},{.2,.5,.5},{.7,.5,.5},{.3,.7,1.2},{.6,.7,1.2}}
for side=1,2 do
 local sign=side==1 and 1 or -1;local group=side==1 and 'seat_FL'or 'seat_FR';local ids={}
 for i,p in ipairs(points)do
  local id=(side-1)*6+i;data.nodes[id]={cid=id,pos=vec3(sign*p[1],p[2],p[3]),group={group},firstGroup=side};ids[#ids+1]=id
 end
 data.flexbodies[side]={mesh=group,group={group,'floor'},_group_nodes=ids}
end
data.nodes[20]={pos=vec3(-1,1,0),group={'floor'},firstGroup=3}
data.nodes[21]={pos=vec3(1,1,0),group={'floor'},firstGroup=3}
data.nodes[22]={pos=vec3(0,2,0),group={'floor'},firstGroup=3}
local vertices={vec3(-.7,1,.5),vec3(.7,1,.5),vec3(-.7,1.5,1.2),vec3(.7,1.5,1.2)}
local scans=0
local object={getVertexCount=function()return #vertices end,getInitVertexPos=function(_,i)scans=scans+1;return vertices[i+1]end}
local vehicle={getID=function()return 7 end,getFlexmesh=function()return object end}
data.flexbodies[3]={mesh='car_seats_R',fid=3,_group_nodes={20,21,22}}
data.flexbodies[4]={mesh='car_seat_logo_FR',_group_nodes={1,2,3}}
legacy.prepare(data)
assert(#data.flexbodies[1].hotwSeatNodes==6)
for _,node in pairs(data.nodes)do node.group=nil end
gameplay_seatOccupants={getSeats=function()return {}end,setDummyOccupant=function()error('Legacy Bob mutation')end}
local seats,rows=bindings.discover(vehicle,data)
assert(#seats==4 and rows==2,'Legacy seat/bench discovery failed')
local drivers=0
for _,seat in ipairs(seats)do
 assert(seat.available and seat.legacy and not seat.partPath)
 if seat.driver then drivers=drivers+1;assert(seat.position.x>0,'LHD driver wrong')end
 require('hotw/passengerOccupants').ensure(vehicle,seat)
end
assert(drivers==1 and scans==4,'Missing driver or repeated mesh scan')
data.cameraRefNodes.driver.ref=7
seats=bindings.discover(vehicle,data)
for _,seat in ipairs(seats)do if seat.driver then assert(seat.position.x<0,'RHD driver wrong')end end
-- The Silvia RHD camera can reference the left/central chassis. Its actual
-- steering column, rather than that camera anchor, selects the driver's seat.
jsonReadFile=function()return {}end
data.cameraRefNodes.driver.ref=1
data.props={{func='steering',mesh='test_steeringwheel',pid=0,idRef=7}}
seats=bindings.discover(vehicle,data)
for _,seat in ipairs(seats)do if seat.driver then assert(seat.position.x<0,'Steering column did not override misleading RHD camera ref')end end
data.props[1].idRef=1
seats=bindings.discover(vehicle,data)
for _,seat in ipairs(seats)do if seat.driver then assert(seat.position.x>0,'LHD steering column ignored')end end
-- The Stagea's steering reference is on the left despite the RHD mesh.
vehicle.getProp=function()return {getBaseTranslationGlobal=function()return vec3(-.37,-.43,.87)end}end
seats=bindings.discover(vehicle,data)
for _,seat in ipairs(seats)do if seat.driver then assert(seat.position.x<0,'RHD mesh origin lost to opposite-side reference node')end end
vehicle.getProp=function()return {getBaseTranslationGlobal=function()return vec3(.37,-.43,.87)end}end
seats=bindings.discover(vehicle,data)
for _,seat in ipairs(seats)do if seat.driver then assert(seat.position.x>0,'LHD mesh origin did not override stale camera/reference')end end
vehicle.getProp=nil
data.flexbodies[2].hidden=true
seats=bindings.discover(vehicle,data);assert(#seats==3,'Hidden/removed seat was offered')
data.flexbodies={};seats=bindings.discover(vehicle,data);assert(#seats==0,'Invented seats without actual seat meshes')
''')
print('PASS: native-free seat cages, real rear bench geometry, LHD/RHD, group stripping, hidden seats, duplicate decoration exclusion and no Bob mutation.')
