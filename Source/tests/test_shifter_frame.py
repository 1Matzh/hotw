# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""A calibrated grip stays in the cabin frame when Body moves or rotates."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime()
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
lua.execute('''
function deepcopy(v)if type(v)~='table' then return v end;local r={};for k,x in pairs(v)do r[k]=deepcopy(x)end;return r end
package.loaded['hotw/calibrationFiles']={get=function()return {wheels={}}end}
local debug=false
package.loaded['hotw/uiSettings']={get=function()return {debug={enabled=debug}}end}
function jsonReadFile()return {}end
local m=require('hotw/clipIK').rigMath
local V={};V.__index=V
local function v(x,y,z)return setmetatable({x=x,y=y,z=z},V)end
local function array(a)return {a.x,a.y,a.z}end
local function vector(a)return v(a[1],a[2],a[3])end
function V.__add(a,b)return v(a.x+b.x,a.y+b.y,a.z+b.z)end
function V.__sub(a,b)return v(a.x-b.x,a.y-b.y,a.z-b.z)end
function V.__mul(a,b)return v(a.x*b,a.y*b,a.z*b)end
function V:dot(b)return self.x*b.x+self.y*b.y+self.z*b.z end
function V:cross(b)return v(self.y*b.z-self.z*b.y,self.z*b.x-self.x*b.z,self.x*b.y-self.y*b.x)end
local point=v(.25,-.2,.45)
local vehicle={getID=function()return 17 end,getPosition=function()return v(0,0,0)end,
 getDirectionVector=function()return v(0,1,0)end,getDirectionVectorUp=function()return v(0,0,1)end,
 queueLuaCommand=function()end,getProp=function()return {getLiveTransformWorld=function()return {getColumn=function()return point end}end}end}
be={getPlayerVehicle=function()return vehicle end}
local shifts=require('hotw/shiftAnimation');local settings=require('hotw/leverSettings')
shifts.bind(vehicle,{props={{mesh='console_shifter',pid=0,func='dualAxisY'}}},v(0,0,0))
local id=settings.open().session
assert(settings.preview(id,{lever={position={.03,-.02,.04},rotation={0,0,12}}}).success)
local function rz(a)return {math.cos(a),-math.sin(a),0,math.sin(a),math.cos(a),0,0,0,1}end
local cab=rz(.24)
local cabin={getColumn=function(_,i)return v(cab[i+1],cab[i+4],cab[i+7])end}
local expected=m.add(array(point),m.apply(cab,settings.current().position))
local worldTurn=m.mul(m.mul(cab,rz(math.rad(12))),m.inverse(cab))
for k=1,20 do
 local body=rz(k*.1);local origin=v(k*.01,-k*.02,k*.003)
 local inv=setmetatable({},{__mul=function(_,p)return vector(m.apply(m.inverse(body),array(p)))end})
 local state=shifts.step(0,k%2==0)
 assert(state.R.clip=='lever' and state.R.time==.36,'Paused editor preview not held')
 shifts.updateTarget(vehicle,origin,inv,cabin)
 local contact=m.add(array(origin),m.apply(body,state.target))
 assert(m.length(m.sub(contact,expected))<1e-9,'Body changed calibrated contact')
 local turn=m.mul(m.mul(body,state.handRotation),m.inverse(body))
 for i=1,9 do assert(math.abs(turn[i]-worldTurn[i])<1e-9,'Body changed calibrated rotation')end
end
assert(settings.preview(id,{lever={position={.03,-.02,.04},rotation={0,88,0}}}).success)
local state=shifts.step(0,false)
local inv=setmetatable({},{__mul=function(_,p)return p end})
shifts.updateTarget(vehicle,v(0,0,0),inv,cabin)
assert(state.gripRotation[2]==88,'Legacy Twist still rotates around cabin Y')
for i,x in ipairs({1,0,0,0,1,0,0,0,1})do assert(math.abs(state.handRotation[i]-x)<1e-9,'Legacy twist bends wrist in cabin space')end
settings.close(id,false)
for i=1,10 do shifts.step(.1,false)end
local inv=setmetatable({},{__mul=function(_,p)return p end})
shifts.updateTarget(vehicle,v(0,0,0),inv,cabin)
assert(not shifts.diagnostics().contact,'Idle pose should not sample target without debug')
debug=true;shifts.updateTarget(vehicle,v(0,0,0),inv,cabin)
assert(shifts.diagnostics().contact,'Idle debug must expose IK contact')
shifts.reset();assert(not shifts.diagnostics().contact and not settings.editing())
''')
print('PASS: 20 Body transforms preserve cabin grip position/rotation, paused preview, release and idle debug contact')
