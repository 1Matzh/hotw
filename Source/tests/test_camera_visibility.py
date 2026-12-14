# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Interior visibility uses the camera mode shipped by Enhanced Interior Camera."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
source=(root/'mod/lua/common/hotw/fullBodyRenderer.lua').read_text()
visibility=source[source.index('local function visibility('):source.index('local function transform(')]
lua.execute('''
local meshes={'rig_hotw_gloves_0','rig_hotw_sleeves_0','rig_hotw_head_0','rig_hotw_neck_0','rig_hotw_collar_0','rig_hotw_neck_cover','rig_hotw_body'}
local meshList={};for _,name in ipairs(meshes) do meshList[#meshList+1]={name=name} end
local visibilityKey;local hidden={};local obj={setMeshHidden=function(_,name,value) hidden[name]=value end}
'''+visibility+'''
local policy=require('hotw/cameraPolicy')
local preferences={hands=true,arms=true,body=true,head=true}
for _,camera in ipairs({'driver','enhanceddriver','DynamicDriverCamera','occupant.FL','occupant.FR','orbit','free','chase','onboard','topDown','other_mod_camera','occupantPreview'}) do
  core_camera={getActiveCamName=function() return camera end}
  local interior=policy.isInterior();visibility(preferences,interior)
  assert(interior==(camera=='driver' or camera=='enhanceddriver' or camera=='DynamicDriverCamera' or camera:find('^occupant%.')~=nil))
  assert(hidden.rig_hotw_head_0==interior and hidden.rig_hotw_neck_0==interior and hidden.rig_hotw_collar_0==interior)
  assert(hidden.rig_hotw_neck_cover==not interior)
  assert(not hidden.rig_hotw_body and not hidden.rig_hotw_gloves_0 and not hidden.rig_hotw_sleeves_0)
end
preferences.head=false;visibility(preferences,false);assert(hidden.rig_hotw_head_0)
''')
print('PASS: normal/enhanced interior hide head, neck and collar, close the torso, and preserve limbs; external cameras and manual visibility remain correct.')

lua.execute('''
local policy=require('hotw/cameraPolicy').newInstance(require,1)
local old,new={},{}
local vector={}
function vec3(x,y,z)return setmetatable({x=x,y=y,z=z},vector)end
function vector.__sub(a,b)return vec3(a.x-b.x,a.y-b.y,a.z-b.z)end
function vector.__add(a,b)return vec3(a.x+b.x,a.y+b.y,a.z+b.z)end
local vehicle={getID=function()return 7 end,getPosition=function()return vec3(0,0,10) end,
  getDirectionVector=function()end,getDirectionVectorUp=function()end}
local rotation=setmetatable({},{__mul=function(_,point)return point end})
function rotation:inversed()return self end
quatFromDir=function()return rotation end
local activeCamera='occupant.FL'
local seat='FL'
local current={vehicleId=7,seatId='FL',permissionMode='driver'}
local calls={}
local stock=function(_,data) data.res.pos:set(data.pos+vec3(3,6,2.08));data.res.rot='look';return true end
local camera={update=stock}
be={getPlayerVehicleID=function(_,player)assert(player==1);return 7 end}
gameplay_seatOccupants={
  getPlayerPresence=function(player)assert(player==1);return current end,
  getSeats=function()return {{seatId=seat,isDriver=true,occupied=current.seatId==seat,player=current.seatId==seat and 1 or nil}}end,
  requestEnterSeat=function(id,nextSeat,player,override)
    assert(id==7 and player==1 and nextSeat==seat and override==nil)
    calls[#calls+1]=nextSeat;current={vehicleId=7,seatId=nextSeat,permissionMode='driver'};return true
  end,
  requestUnseatedPresence=function(player,id,mode)
    assert(player==1 and id==7 and mode=='driver')
    current={vehicleId=id,permissionMode=mode,permissionOverride=mode};return true
  end
}
core_camera={
  getActiveCamName=function(player)assert(player==1);return activeCamera end,
  getContextIdForPlayer=function(player)assert(player==1);return 'split' end,
  getCameraDataById=function(_,context)assert(context=='split');return {[activeCamera]=camera}end,
  getDriverCameraNameById=function()return 'occupant.'..seat end,
  setByName=function(player,name)assert(player==1);activeCamera=name end
}
policy.updatePresence(vehicle,old)
policy.prepareVehicleReplacement(7,old)
seat='FR';current={vehicleId=7,seatId='FL',permissionMode='passenger'}
policy.updatePresence(vehicle,new)
assert(#calls==1 and calls[1]=='FR' and activeCamera=='occupant.FR')
assert(current.permissionMode=='driver' and current.seatId==nil)
policy.restorePresence()
assert(current.seatId=='FR' and #calls==2)
current={vehicleId=7,seatId='FL',permissionMode='passenger'}
policy.invalidatePresence();policy.updatePresence(vehicle,new)
assert(current.permissionMode=='passenger' and current.seatId=='FL' and #calls==2)
local pos={set=function(self,value)self.x,self.y,self.z=value.x,value.y,value.z end}
local data={veh=vehicle,pos=vec3(0,0,10),res={pos=pos,rot=nil}}
setmetatable(pos,vector)
policy.updateHeadCamera(vehicle,'split',vec3(4,5,12))
assert(camera:update(data) and math.abs(pos.z-12)<1e-8 and pos.x==4 and pos.y==5 and data.res.rot=='look')
policy.updateHeadCamera(vehicle,'split',vec3(4,5,14))
data.pos=vec3(0,0,20)
assert(camera:update(data) and math.abs(pos.z-24)<1e-8)
policy.clearHeadCamera()
assert(camera.update==stock and camera:update(data) and math.abs(pos.z-22.08)<1e-8)
activeCamera='DynamicDriverCamera'
policy.updateHeadCamera(vehicle,'split',vec3(4,5,14))
assert(policy.isInterior() and camera:update(data) and math.abs(pos.z-24)<1e-8 and data.res.rot=='look')
policy.clearHeadCamera()
assert(camera.update==stock)
local saved
FS={directoryCreate=function(_,path)assert(path=='/settings/hotw');return true end}
jsonWriteFile=function(_,value)saved=value;return true end
jsonReadFile=function()return saved end
package.loaded['hotw/interiorCameras']=nil
local cameras=require('hotw/interiorCameras')
assert(cameras.state(1).interior and cameras.state(1).canRemove and not cameras.state(1).canAdd)
assert(not cameras.change(1,'remove','driver').success)
assert(cameras.change(1,'remove','DynamicDriverCamera').canAdd)
assert(cameras.change(1,'add','DynamicDriverCamera').interior)
activeCamera='OtherDriver'
assert(cameras.change(1,'add','OtherDriver').interior)
assert(not cameras.change(1,'add','some-inactive-camera').success)
package.loaded['hotw/interiorCameras']=nil
assert(require('hotw/interiorCameras').state(1).interior)
local freshPolicy=require('hotw/cameraPolicy').newInstance(require,1)
local customUpdate=function(_,frame)
 frame.res.pos:set(vec3(-15,-15,-15))
 frame.pos:set(vec3(8,9,10))
 frame.res.rot='custom look'
 return false
end
camera.update=customUpdate
freshPolicy.updateHeadCamera(vehicle,'split',vec3(1,2,3))
data.pos=vec3(0,0,10)
data.pos.set=pos.set
assert(freshPolicy.isInterior() and camera:update(data)==false and pos.x==1 and pos.y==2 and pos.z==3)
assert(data.res.rot=='custom look')
freshPolicy.clearHeadCamera()
assert(camera.update==customUpdate)
assert(not require('hotw/interiorCameras').change(1,'remove','OtherDriver').interior)
''')
print('PASS: RHD driver seat, passenger camera, stock head anchor and persistent custom first-person modes with independent movement.')
