# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Tab rebinds real calibration/renderer modules without baking another actor."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
lua.execute(r'''
function log(level,tag,message)if level=='E' then error(tag..': '..message)end end
function deepcopy(t)if type(t)~='table'then return t end local c={}for k,v in pairs(t)do c[k]=deepcopy(v)end return c end
local disk,objects={},{}
local reads,writes,bakes,prepares,shapes,compiles,creates=0,0,0,0,0,0,0
local colorsAttached,colorsDetached=0,0
local function config(x)
 return {L={position={x,0,0},rotation={0,0,0}},R={position={-x,0,0},rotation={0,0,x*100}},
 arms={position={0,x,0},rotation={0,0,0},natural=true,bend=x,elbowWidth=x}}
end
local hands={schema=1,wheels={}};local body={schema=1,vehicles={}}
local vehicles,current={},1
local lastAnchor,lastAlignment
for i=1,6 do
 local id=i;local cfg=config(i*.01);local car='/vehicles/test'..i..'/'
 hands.wheels['wheel_'..i]=cfg;body.vehicles[car]=cfg.arms
 local wheel={mesh='wheel_'..i,func='steering',pid=1,rotation={x=0,y=1,z=0}}
 local helper={mesh='hotw_arms_prop',func='hotw_neutral',pid=2}
 local native={getBaseTranslationGlobal=function()return 'anchor:'..id end}
 local matrix={toQuatF=function()end,getColumn=function()return 0 end}
 local prop={setAlpha=function()end,setVisible=function()end,getLiveTransformWorld=function()return matrix end,
  setBaseTranslationGlobal=function(_,value)assert(value=='anchor:'..id);lastAnchor=id end}
 local vehicle={getID=function()return id end,getPosition=function()return 0 end,
  getProp=function(_,pid)return pid==1 and native or pid==2 and prop end}
 vehicle.data={vehicleDirectory=car,props={wheel,helper}}
 vehicles[i]=vehicle
end
disk['/settings/hotw/hands.json']=deepcopy(hands)
disk['/settings/hotw/body.json']=deepcopy(body)
disk['/settings/hotw/feet.json']={poses={}}
be={getPlayerVehicle=function()return vehicles[current]end,getObjectByID=function(_,id)return vehicles[id]end}
core_vehicle_manager={getVehicleData=function(id)return{vdata=vehicles[id].data}end}
function jsonReadFile(path)
 if path=='/meshes.json'then return{meshes={}}end
 return deepcopy(disk[path])
end
function jsonWriteFile()error('Vehicle switching must not save anything')end
function readFile(path)
 reads=reads+1
 if path=='/hotw/motion/driver.dae'then return 'immutable steering source'end
 return disk[path]
end
function writeFile(path,value)
 assert(path:find('/temp/hotw/full-body/',1,true)==1,'Unexpected write: '..path)
 writes=writes+1;disk[path]=value;return true
end
FS={directoryCreate=function()end}
local poseMath=require('hotw/clipIK').rigMath
package.loaded['hotw/clipIK']={rigMath=poseMath,
 build=function()bakes=bakes+1;error('Tab must not bake a calibrated DAE')end,
 liveEditor=function(c,s,f)return{live=true,values=c,side=s,field=f,clips={},revision=0}end}
local editorConfig
local actor={fullBodyActive=true,setPreview=function()end,hide=function()end,clear=function()end,
 setAsset=function(path,edit)assert(path=='/hotw/motion/driver.dae');editorConfig=edit end,
 getFrame=function()return{steeringAngle=0}end,draw=function()return 49/99,0 end}
package.loaded['hotw/animatedActor']=actor
package.loaded['hotw/fullBodyRig']={prepare=function(source)
 assert(source=='immutable steering source');prepares=prepares+1;return{}
end,shape=function()shapes=shapes+1;return'character geometry'end}
package.loaded['hotw/seatAnchor']={detach=function()end,clear=function()end,update=function(v,d,o,r,a)lastAlignment=a;return nil end}
package.loaded['hotw/pedalTargets']={reset=function()end,clear=function()end}
package.loaded['hotw/headLook']={reset=function()end}
package.loaded['hotw/shiftAnimation']={reset=function()end}
package.loaded['hotw/idleAnimation']={reset=function()end}
package.loaded['hotw/officialDriver']={restore=function()end}
package.loaded['hotw/editorCamera']={stop=function()end}
package.loaded['hotw/handGizmo']={hide=function()end}
package.loaded['hotw/characterColors']={attach=function()colorsAttached=colorsAttached+1 end,detach=function()colorsDetached=colorsDetached+1 end}
package.loaded['hotw/characters']={current=function()return{id='default',model='/model.dae',nativeReady=true,materials='/materials.json',meshes='/meshes.json'}end}
package.loaded['hotw/wheelFrame']={rotation=function()return{}end}
package.loaded['hotw/rigCache']={clean=function()end,bodyDirectory=function()return '/temp/hotw/full-body/'end,cleanFullBody=function()
 for path in pairs(disk)do if path:find('/temp/hotw/full-body/',1,true)==1 then disk[path]=nil end end
end,nativeShape=function(path)compiles=compiles+1;return path:gsub('%.dae$','_native.cdae')end}
function hptimer()return{stopAndReset=function()end}end
function quat()return{}end
function loadJsonMaterialsFile()end
local nativeActor
scenetree={findObject=function(name)return objects[name]end}
TorqueScriptLua={exec=function(path)
 local name=assert(disk[path]:match('singleton TSShapeConstructor%(([%w_]+)%)'))
 local function object(n)
  objects[n]={delete=function()objects[n]=nil end,setHidden=function()end,
   playThread=function()return true end,setThreadTimeScale=function()end}
  return objects[n]
 end
 object('hotwFullBodyDefinition');nativeActor=object('hotwFullBodyDriver');object(name);creates=creates+1
end}
local preview=require('hotw/previewRenderer');local wheelSettings=require('hotw/wheelSettings')
local function draw()
 local v=vehicles[current];preview.draw(v,v.data,nil,nil,{},true,{value=0,wheelKey='wheel_'..current},.016,.016)
 assert(wheelSettings.currentValues().L.position[1]==hands.wheels['wheel_'..current].L.position[1])
 assert(wheelSettings.currentPoseConfig().values.arms.bend==body.vehicles[v.data.vehicleDirectory].bend)
 assert(lastAnchor==current and lastAlignment.bend==body.vehicles[v.data.vehicleDirectory].bend,'Stale vehicle references')
end
draw();assert(prepares==1 and shapes==1 and compiles==1 and creates==1 and bakes==0)
local originalActor=nativeActor;local originalReads,originalWrites=reads,writes
local start=os.clock()
for n=1,120 do
 local old=current;current=n%6+1
 preview.vehicleSwitched(old,current,0);draw()
 assert(nativeActor==originalActor and creates==1,'Switch replaced the existing character')
end
switchMs=(os.clock()-start)*1000/120
assert(reads==originalReads and writes==originalWrites and bakes==0,'Tab generated/parses steering assets')
assert(prepares==1 and shapes==1 and compiles==1,'Tab reimported the character')
assert(colorsAttached==1 and colorsDetached==0,'Tab restarted character colors')
assert(require('hotw/calibrationFiles').same(hands,disk['/settings/hotw/hands.json']))
assert(require('hotw/calibrationFiles').same(body,disk['/settings/hotw/body.json']))
-- Reset republishes the vehicle props. Keep the mesh, rebind the actual pivot.
vehicles[current].data=deepcopy(vehicles[current].data);preview.reset(current);draw()
assert(creates==1 and prepares==1)
preview.clear();wheelSettings.clearSession()
assert(next(objects)==nil and wheelSettings.currentPoseConfig()==nil)
for path in pairs(disk)do assert(not path:find('/temp/hotw/full-body/',1,true),'Temporary shape leak')end
''')
print(f'PASS: 120 switches across 6 distinct calibrations: {lua.globals().switchMs:.3f} ms/switch in Lua; 1 actor/import/rig preparation, no calibration baking/writes or color regeneration; reset and cleanup passed.')
