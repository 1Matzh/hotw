"""Use BeamNG quaternion conventions to verify the rigid seat reference."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
lua.execute(Path('G:/SteamLibrary/steamapps/common/BeamNG.drive/lua/common/mathlib.lua').read_text())
lua.execute("""
function MatrixF()
 local cols={[0]=vec3(1,0,0),vec3(0,1,0),vec3(0,0,1),vec3(0,0,0)}
 local t={}
 function t:setColumn(i,v) cols[i]=vec3(v) end
 function t:getColumn(i) return cols[i] end
 function t:toQuatF() return quatFromDir(cols[1],cols[2]) end
 function t:setFromEuler(v)
   local r=quatFromEuler(v.x,v.y,v.z)
   for i=0,2 do local a=vec3(0,0,0); a[i==0 and 'x' or i==1 and 'y' or 'z']=1; cols[i]=r*a end
 end
 function t:mul(b)
   local result=MatrixF()
   for i=0,2 do local p=b:getColumn(i);result:setColumn(i,cols[0]*p.x+cols[1]*p.y+cols[2]*p.z) end
   result:setColumn(3,cols[3]); return result
 end
 return t
end
chassis=quatFromEuler(.1,-.2,.7); location=vec3(0,0,0)
vehicle={getID=function() return 1 end,getPosition=function() return location end,
 getDirectionVector=function() return chassis*vec3(0,1,0) end,
 getDirectionVectorUp=function() return chassis*vec3(0,0,1) end,
 getNodePosition=function() error('A deformable node was used') end}
vehicleData={}
""")
lua.globals().seat=lua.execute((root/'mod/lua/common/hotw/seatAnchor.lua').read_text())
lua.execute("""
local localPos=vec3(.4,.3,1.1)
local relative=quatFromEuler(.25,0,0)
local function wheel() return location+chassis*localPos,relative*chassis end
local p,r=wheel()
assert(seat.update(vehicle,vehicleData,location,r,{})==nil,'Root must not bind')
assert(seat.update(vehicle,vehicleData,p,r,{})==nil)
assert(seat.update(vehicle,vehicleData,p,r,{})==nil)
local base=assert(seat.update(vehicle,vehicleData,p,r,{}))
assert((base:getColumn(3)-p):length()<1e-6)
for _,axis in ipairs({0,1,2}) do
 local a=vec3(0,0,0);a[axis==0 and 'x' or axis==1 and 'y' or 'z']=1
 assert((base:getColumn(axis)-r*a):length()<1e-6,'Initial basis mismatch')
end
for _,rotation in ipairs({quatFromEuler(0,0,0),quatFromEuler(.5,-.8,2),quatFromEuler(2,.3,-1)}) do
 chassis=rotation;location=vec3(80,-100,50)
 local origin,rot=wheel()
 local result=assert(seat.update(vehicle,vehicleData,origin+vec3(0,5,3),quatFromEuler(1,2,3),{}))
 assert((result:getColumn(3)-origin):length()<1e-6,'Seat drifted with displaced wheel')
 for _,axis in ipairs({0,1,2}) do
  local a=vec3(0,0,0);a[axis==0 and 'x' or axis==1 and 'y' or 'z']=1
  assert((result:getColumn(axis)-rot*a):length()<1e-6,'Quaternion composition changed the seated orientation')
 end
end
-- Leaving and returning to a crashed vehicle must retain its original seat.
local original=seat.update(vehicle,vehicleData,wheel())
seat.detach()
local p,r=wheel()
local returned=assert(seat.update(vehicle,vehicleData,p+vec3(0,5,3),quatFromEuler(1,2,3),{}))
assert((returned:getColumn(3)-original:getColumn(3)):length()<1e-6,'Reentry rebound the body to the damaged wheel')
-- Rebuilding JBeam data must discard a stale rest reference for this ID.
vehicleData={}
assert(seat.update(vehicle,vehicleData,p+vec3(0,1,0),r,{})==nil)
assert(seat.update(vehicle,vehicleData,p+vec3(0,1,0),r,{})==nil)
local rebuilt=assert(seat.update(vehicle,vehicleData,p+vec3(0,1,0),r,{}))
assert((rebuilt:getColumn(3)-(p+vec3(0,1,0))):length()<1e-6,'Rebuilt vehicle reused stale seat geometry')
""")
print('PASS: root spawn rejected; rigid position/orientation survives translation, braking pitch, roll and wheel displacement.')
