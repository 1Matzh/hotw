# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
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
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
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
 local x,y,z=seat.editorAxes();local editor=quatFromDir(-vehicle:getDirectionVector(),vehicle:getDirectionVectorUp())
 assert((x-editor*vec3(1,0,0)):length()<1e-6 and(y-editor*vec3(0,1,0)):length()<1e-6 and(z-editor*vec3(0,0,1)):length()<1e-6,'Foot editor followed body rotation instead of the cabin')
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

-- The driver's seat can move independently of the chassis (suspended cab
-- and air seat). Use its attached reference, not the occupant's head node.
seat.clear()
local seatPosition=vec3(.6,-2,1.8)
local seatRotation=quatFromEuler(.1,.02,0)
local nodeReads=0
vehicle.getNodePosition=function(_,id)
 nodeReads=nodeReads+1
 if id==10 then return seatPosition end
 if id==11 then return seatPosition+seatRotation*vec3(.3,0,0) end
 if id==12 then return seatPosition+seatRotation*vec3(0,.3,0) end
 error('Passenger or sprung head node used')
end
vehicleData={nodes={[10]={},[11]={},[12]={}},
 occupantSlotsById={FL={defaultPermissionMode='passenger'},FR={defaultPermissionMode='driver',cameraName='occupant.FR'}},
 cameraRefNodes={['occupant.FR']={ref=10,left=11,back=12},['occupant.FL']={ref=99,left=98,back=97}}}
local originalSeatPosition,originalSeatRotation=vec3(seatPosition),quat(seatRotation)
local posePosition=location+seatPosition+seatRotation*vec3(.05,.4,.2)
local poseRotation=quatFromEuler(.3,0,.2)
assert(seat.update(vehicle,vehicleData,location,poseRotation,{})==nil,'Seat frame accepted a root placeholder')
assert(seat.update(vehicle,vehicleData,posePosition,poseRotation,{})==nil)
assert(seat.update(vehicle,vehicleData,posePosition,poseRotation,{})==nil)
local original,kind=seat.update(vehicle,vehicleData,posePosition,poseRotation,{})
assert(kind=='seat nodes' and seat.diagnostics().reference.name=='occupant.FR')
assert((original:getColumn(3)-posePosition):length()<1e-6,'Existing calibration moved on first seat binding')
local localBodyPosition=originalSeatRotation:inversed()*(posePosition-location-originalSeatPosition)
local localAxes={}
for i=0,2 do localAxes[i]=originalSeatRotation:inversed()*original:getColumn(i) end
local before=nodeReads
for i=1,60 do
 seatPosition=originalSeatPosition+vec3(.02*math.sin(i),.03*math.cos(i),.08*math.sin(i*.1))
 seatRotation=quatFromEuler(.25*math.sin(i*.1),.12*math.cos(i*.1),.04)
 chassis=quatFromEuler(-.1,0,.2) -- chassis and cabin need not agree
 local adjusted,kind,cabin=seat.update(vehicle,vehicleData,posePosition+vec3(1,2,3),quatFromEuler(2,1,3),{})
 assert(kind=='seat nodes')
 assert((adjusted:getColumn(3)-(location+seatPosition+seatRotation*localBodyPosition)):length()<1e-6,'Body detached from suspended seat')
 for axis=0,2 do assert((adjusted:getColumn(axis)-seatRotation*localAxes[axis]):length()<1e-6,'Cab pitch/roll did not carry the body') end
 assert((cabin:getColumn(3)-adjusted:getColumn(3)):length()<1e-6)
end
assert(nodeReads-before==60*3,'Seat tracking rescanned nodes instead of reading three references')
local last=seat.update(vehicle,vehicleData,posePosition,poseRotation,{})
seat.detach()
local reentry=seat.update(vehicle,vehicleData,posePosition+vec3(5,0,0),poseRotation,{})
assert((reentry:getColumn(3)-last:getColumn(3)):length()<1e-6,'Reentry recaptured a different seat offset')
local readNode=vehicle.getNodePosition
vehicle.getNodePosition=function() return vec3(0,0,0) end
assert(seat.update(vehicle,vehicleData,posePosition,poseRotation,{})==nil,'Collapsed reference generated an invalid pose')
vehicle.getNodePosition=readNode
assert(seat.update(vehicle,vehicleData,posePosition,poseRotation,{}))
seat.clear()
for _,id in ipairs({10,11,12}) do vehicleData.nodes[id].partOrigin='occupant_generic' end
vehicle.getNodePosition=function() error('Generic occupant camera gizmo must not anchor the body') end
assert(not seat.update(vehicle,vehicleData,posePosition,poseRotation,{}))
assert(not seat.update(vehicle,vehicleData,posePosition,poseRotation,{}))
local _,kind=seat.update(vehicle,vehicleData,posePosition,poseRotation,{})
assert(kind=='rigid cabin','Generic camera reference should keep the proven chassis fallback')
""")
print('PASS: chassis fallback and suspended-seat translation/pitch/roll, RHD driver selection, unchanged calibration, bounded node reads, reentry and invalid references.')
