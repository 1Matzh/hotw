# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Mixed body bindings must never select a roof; props follow their grasp."""
from pathlib import Path
import json,sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime()
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
catalog=json.loads((root/'mod/hotw/shifterContacts.json').read_text())
contacts=catalog['props']
def table(v):
    if isinstance(v,dict):return lua.table_from({k:table(x)for k,x in v.items()})
    if isinstance(v,list):return lua.table_from([table(x)for x in v])
    return v
lua.globals().jsonReadFile=lambda _:table(catalog)
lua.execute('''
local t=require('hotw/shifterTarget')
local V={};V.__index=V
local function v(x,y,z)return setmetatable({x=x,y=y,z=z},V)end
function V.__add(a,b)return v(a.x+b.x,a.y+b.y,a.z+b.z)end
function V.__mul(a,b)return v(a.x*b,a.y*b,a.z*b)end
function V.__sub(a,b)return v(a.x-b.x,a.y-b.y,a.z-b.z)end
function V:cross(b)return v(self.y*b.z-self.z*b.y,self.z*b.x-self.x*b.z,self.x*b.y-self.y*b.x)end
function V:dot(b)return self.x*b.x+self.y*b.y+self.z*b.z end
function V:squaredLength()return self:dot(self)end
function V:normalize()local s=math.sqrt(self:squaredLength());self.x=self.x/s;self.y=self.y/s;self.z=self.z/s end
vec3=function(p)return v(p[1],p[2],p[3])end
local data={nodes={[0]={cid=0,pos=v(0,0,1.5),group={'car_body'}},
 [1]={cid=1,pos=v(0,-.3,.62),group={[4]='car_shifter_knob_M'}},
 [2]={cid=2,pos=v(0,-.3,.55),group={'car_shifter_knob_M','car_shifter_boot_M'}}},
 flexbodies={{mesh='car_shifter_knob_M',_group_nodes={0,1,2}},{mesh='car_shifter_panel',_group_nodes={0}}}}
t.prepare(data)
assert(#data.flexbodies[1].hotwContactNodes==2,'Lost exact mixed-group membership')
for _,n in pairs(data.nodes)do n.group=nil end
t.prepare(data);assert(#data.flexbodies[1].hotwContactNodes==2,'Reload erased captured groups')
t.bind(data);assert(t.diagnostics().node==1 and t.key()=='car_shifter_knob_M','Roof/panel selected over knob')
local covet={nodes={[0]=data.nodes[0],[1]={cid=1,pos=v(0,0,.5),group={'covet_shifter_M'}},
 [2]={cid=2,pos=v(0,0,.3),group={'covet_shifterbase_M'}}},flexbodies={{mesh='covet_shifter_lever_M',_group_nodes={1,2,0}}}}
t.prepare(covet);assert(#covet.flexbodies[1].hotwContactNodes==1)
t.bind(covet);assert(t.diagnostics().node==1,'Bare manual shifter group was rejected or included base/roof')
-- Piccolina's stock 4/5-speed lever and boot share one flexbody. Its real tip
-- sh_l3 belongs to the boot group; the transmission and base are not targets.
for _,gears in ipairs({'4M','5M'})do
 local piccolina={nodes={[0]={cid=0,pos=v(0,0,1.5),group='body'},
  [1]={cid=1,pos=v(0,-.43,.613),group={'autobello_shifterboot_M'}},
  [2]={cid=2,pos=v(.03,-.475,.5),group='autobello_shifterboot_M'},
  [3]={cid=3,pos=v(.05,-.505,.38),group='autobello_shifterbase_M'}},
  flexbodies={{mesh='autobello_shifter_'..gears,_group_nodes={0,1,2,3},hotwContactNodes={}}}}
 t.prepare(piccolina);assert(#piccolina.flexbodies[1].hotwContactNodes==2)
 for _,n in pairs(piccolina.nodes)do n.group=nil end
 t.bind(piccolina);assert(t.isPresent()and t.diagnostics().node==1 and t.key()=='autobello_shifter_'..gears,'Piccolina tip missing')
end
t.bind(data)
local origin=v(10,20,30);local yaw=0
local vehicle={getPosition=function()return origin end,getNodePosition=function(_,id)return data.nodes[id].pos end,
 getProp=function()return {getLiveTransformWorld=function()return {getColumn=function(_,i)
  if i==0 then return v(math.cos(yaw),math.sin(yaw),0)
  elseif i==1 then return v(-math.sin(yaw),math.cos(yaw),0)
  elseif i==2 then return v(0,0,1)else return v(.2,.3,.4)end
 end}end}end}
assert(math.abs(t.position(vehicle).z-30.62)<1e-9)
data.nodes[1].pos=v(.05,-.32,.65)
assert(math.abs(t.position(vehicle).x-10.05)<1e-9,'Live flexbody movement not followed')
-- Old runtime tables may lack phase-2 metadata. First-group identity remains
-- safe even if hundreds of body nodes participate in the flexbody.
local mixed={};for i=1,30 do mixed[i]=0 end;mixed[31]=1
t.bind({groups={car_shifter_knob_M=4},nodes={[0]=data.nodes[0],[1]={cid=1,pos=v(0,0,.6),firstGroup=4}},flexbodies={{mesh='car_shifter_M',_group_nodes=mixed}}})
assert(t.diagnostics().node==1,'Old-data fallback used highest body node')
-- A stale/missing candidate is not a physical target at the vehicle origin.
t.bind({nodes={[0]=data.nodes[0]},flexbodies={{mesh='car_shifter_panel',_group_nodes={0}},{mesh='car_shifter_mount',_group_nodes={0}}}})
assert(not t.isPresent()and not t.key()and not t.position(vehicle),'Fabricated missing target')
-- A column selector wins over a separate transfer-case stick or body mount.
t.bind({nodes=data.nodes,flexbodies={{mesh='car_shifter_T',_group_nodes={1,2}},{mesh='car_shifter_mount',_group_nodes={0}}},
 props={{mesh='roamer_shifter_A',func='gearModeIndex',pid=0},{mesh='roamer_needle_gear',func='gearModeIndex',pid=1}}})
assert(t.key()=='roamer_shifter_A'and t.diagnostics().prop==0 and not t.diagnostics().node)
local a=t.position(vehicle);yaw=.5;local b=t.position(vehicle)
assert(math.abs(a.x-b.x)+math.abs(a.y-b.y)>.02,'Offset failed to follow column rotation')
t.bind({props={{mesh='utv_gear_shifter',func='gearModeIndex',pid=0}}})
assert(t.diagnostics().offset and t.diagnostics().offset[3]>.15,'Aurata uses prop origin instead of knob')
t.bind({props={{mesh='mod_lever',func='ColumnAxisY',pid=7}}})
assert(t.isPresent()and t.key()=='mod_lever','Unknown mod column selector is not adjustable')
t.reset();assert(not t.position(vehicle)and not t.key())
-- Missing native meshes can return FLT_MAX, NaN, or infinities instead of nil.
local live=v(3.4e38,3.4e38,-3.4e38)
local broken={getPosition=function()return origin end,getNodePosition=vehicle.getNodePosition,
 getProp=function()return {getLiveTransformWorld=function()return {getColumn=function(_,i)return i==3 and live or v(1,0,0)end}end}end}
local bad={props={{mesh='missing_shifter_A',func='gearModeIndex',pid=25}}}
t.bind(bad,broken);assert(not t.isPresent()and not t.key()and not t.position(broken),'Missing Jaguar mesh became an IK target')
local fallback={nodes={[1]={cid=1,pos=v(0,0,.6),group='real_shifter_knob'}},props=bad.props}
t.bind(fallback,broken);assert(t.diagnostics().node==1,'Broken prop hid valid physical lever nodes')
t.reset();live=v(.1,.2,.7);t.bind(bad,broken);assert(t.isPresent()and t.position(broken))
for _,invalid in ipairs({v(0/0,0,0),v(math.huge,0,0),v(3.4e38,0,0)})do
 live=invalid;assert(not t.position(broken),'Transient invalid native pose reached the renderer')
end
local jag={nodes={[1]={cid=1,name='f7r',pos=v(-.4,-.4,.6)},
 [2]={cid=2,name='f7l',pos=v(.4,-.4,.6)},[3]={cid=3,name='f8r',pos=v(-.4,.1,.6)}},
 props={{mesh='jagftype15kene_shifter_A',func='gearModeIndex',pid=25}},
 flexbodies={{mesh='jagftype15kene_dash'}}}
local turns=0
broken.getNodePosition=function(_,id)local p=jag.nodes[id].pos;return v(-p.y,p.x,p.z)+v(2,3,0)end
t.bind(jag,broken);assert(t.diagnostics().method=='embedded grip','Embedded Jaguar selector not found')
local contact=t.position(broken)-origin
assert(math.abs(contact.x-(2-.047629))<1e-6 and math.abs(contact.y-3)<1e-6 and math.abs(contact.z-.72)<1e-6,'Measured grip did not follow physical cabin rotation')
jag.nodes[3].pos=jag.nodes[2].pos
assert(not t.position(broken),'Collapsed cabin reference became a target')
t.reset();jag.flexbodies={};t.bind(jag,broken)
assert(not t.isPresent(),'Catalog invented a selector when its containing mesh was absent')
t.reset()
''')
for name in ['etki_shifter_A','roamer_shifter_A','utv_gear_shifter','sbr_shifter_A','rockbouncer_shifter','miramar_shifter_column','miramar_shifter_column_LHD','van_shifter_A']:
    assert name in contacts,name
assert contacts['grp_shifter_knob_a']==[0,0,.1438287]
print('PASS: exact phase-2 knob groups, roof/panel exclusion, hot reload, live node/column movement, main vs transfer selector, missing/mod fallbacks and official contacts')
