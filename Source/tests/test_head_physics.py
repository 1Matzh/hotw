# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Critically damped inertial response, rigid attachment and independent seats."""
from pathlib import Path
import json,sys
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
def table(value):
    if isinstance(value,dict):return lua.table_from({k:table(v)for k,v in value.items()})
    if isinstance(value,list):return lua.table_from([table(v)for v in value])
    return value
lua.globals().readFile=lambda p:(root/'mod'/p.lstrip('/')).read_text(encoding='utf-8')
lua.globals().jsonReadFile=lambda p:table(json.loads((root/'mod'/p.lstrip('/')).read_text(encoding='utf-8')))
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
lua.execute('''
local vector={};vector.__index=vector
function V(x,y,z)return setmetatable({x=x,y=y,z=z},vector)end
function vector.__add(a,b)return V(a.x+b.x,a.y+b.y,a.z+b.z)end
function vector.__sub(a,b)return V(a.x-b.x,a.y-b.y,a.z-b.z)end
function vector.__unm(a)return V(-a.x,-a.y,-a.z)end
function vector.__div(a,b)return V(a.x/b,a.y/b,a.z/b)end
function vector:dot(b)return self.x*b.x+self.y*b.y+self.z*b.z end
function vector:length()return math.sqrt(self:dot(self))end
function vector:cross(b)return V(self.y*b.z-self.z*b.y,self.z*b.x-self.x*b.z,self.x*b.y-self.y*b.x)end
local transform={__mul=function(r,v)return V(r[1]*v.x+r[2]*v.y+r[3]*v.z,r[4]*v.x+r[5]*v.y+r[6]*v.z,r[7]*v.x+r[8]*v.y+r[9]*v.z)end}
function inverse(r)return setmetatable(r,transform)end
owner=1;nodes={};forward=V(0,-1,0);up=V(0,0,1);velocity=V(0,0,0);position=V(0,0,0)
vehicle={getID=function()return owner end,getNodePosition=function()error('Native Bob nodes must not be sampled')end,
getDirectionVector=function()return forward end,getDirectionVectorUp=function()return up end,
getVelocity=function()return velocity end,getPosition=function()return position end}
''')
physics=lua.eval("require('hotw/headPhysics')")
rig=lua.eval("require('hotw/fullBodyRig')")
ik=lua.eval("require('hotw/clipIK')")
def vector(a):return lua.globals().V(*map(float,a))
def rotation(angles):
    x,y,z=np.radians(angles)
    a=np.array([[1,0,0],[0,np.cos(x),-np.sin(x)],[0,np.sin(x),np.cos(x)]])
    b=np.array([[np.cos(y),0,np.sin(y)],[0,1,0],[-np.sin(y),0,np.cos(y)]])
    c=np.array([[np.cos(z),-np.sin(z),0],[np.sin(z),np.cos(z),0],[0,0,1]])
    return c@b@a
def matrix(v):return np.array([v[i]for i in range(1,17)]).reshape(4,4)
rest=np.array([[0,.03,.52],[0,-.03,.71],[0,-.12,.46]])
data=table({'nodes':{i+1:{'pos':vector(p)}for i,p in enumerate(rest)},
            'props':[{'originalMesh':'character_head','idRef':1,'idX':2,'idY':3}]})
asset,_=ik.build(table({s:{'position':[0,0,0],'rotation':[0,0,0]}for s in ('L','R')}))
spec=rig.prepare(asset);ident=table(np.eye(4).ravel().tolist())
neck=spec.names['motion.neck'];head=spec.names['motion.head']
rng=np.random.default_rng(813)
for _ in range(36):
    chassis=rotation(rng.uniform(-70,70,3));body=rotation(rng.uniform(-40,40,3));motion=rotation(rng.uniform(-25,25,3))
    lua.globals().forward=vector(chassis@np.array([0,-1,0]));lua.globals().up=vector(chassis@np.array([0,0,1]))
    physics.reset()
    lua.globals().velocity=vector([0,0,0])
    lua.globals().position=vector([0,0,0])
    inverse=lua.globals().inverse(table(body.T.ravel().tolist()))
    physics.update(lua.globals().vehicle,data,inverse,1/60,True,False)
    lua.globals().velocity=vector(chassis@np.array([.3,-.5,0]))
    result=physics.update(lua.globals().vehicle,data,inverse,.1,True,False)
    actual=np.array([result[i]for i in range(1,10)]).reshape(3,3)
    response=1-(1+1.4)*np.exp(-1.4)
    local=rotation(np.degrees([-.07*response,.054*response,0]))
    # The spring applies roll after pitch (Ry @ Rx).
    expected=body.T@chassis@local@chassis.T@body
    np.testing.assert_allclose(actual,expected,atol=1e-12)
    look=table({'yaw':.2,'pitch':-.1})
    _,base=rig.pose(spec,.5,ident,None,None,0,None,None,look)
    before=[matrix(base[i])for i in range(1,len(base)+1)]
    look.physics=result
    _,posed=rig.pose(spec,.5,ident,None,None,0,None,None,look)
    n,h=matrix(posed[neck]),matrix(posed[head])
    np.testing.assert_allclose(h[:3,:3],expected@before[head-1][:3,:3],atol=1e-10)
    np.testing.assert_allclose(np.linalg.norm(h[:3,3]-n[:3,3]),np.linalg.norm(before[head-1][:3,3]-before[neck-1][:3,3]),atol=1e-12)
    for i in range(1,len(posed)+1):
        if i in (spec.names['motion.eye.L'],spec.names['motion.eye.R']):
            np.testing.assert_allclose(np.linalg.solve(h,matrix(posed[i])),np.linalg.solve(before[head-1],before[i-1]),atol=1e-12)
        elif i not in (head,neck):np.testing.assert_allclose(matrix(posed[i]),before[i-1],atol=0)
assert physics.diagnostics().source=='inertia'
assert physics.update(lua.globals().vehicle,data,inverse,1/60,False,False)is None
assert physics.diagnostics().source=='inactive'
assert physics.update(lua.globals().vehicle,data,inverse,1/60,True,True)is None
legacy=table({'nodes':{},'props':[]});responses=[]
for fps in (30,60,144):
    physics.reset();lua.globals().forward=vector([0,-1,0]);lua.globals().up=vector([0,0,1]);lua.globals().position=vector([0,0,0])
    inverse=lua.globals().inverse(table(np.eye(3).ravel().tolist()))
    for tick in range(fps+1):
        lua.globals().velocity=vector([tick/fps*3,-tick/fps*5,0])
        result=physics.update(lua.globals().vehicle,legacy,inverse,1/fps,True,False)
    responses.append([result[i]for i in range(1,10)])
    paused=list(responses[-1])
    for _ in range(12):result=physics.update(lua.globals().vehicle,legacy,inverse,0,True,False)
    np.testing.assert_allclose([result[i]for i in range(1,10)],paused,atol=0)
    lua.globals().position=vector([1000,0,0])
    result=physics.update(lua.globals().vehicle,legacy,inverse,1/fps,True,False)
    np.testing.assert_allclose([result[i]for i in range(1,10)],np.eye(3).ravel(),atol=1e-12)
np.testing.assert_allclose(responses,[responses[0]]*3,atol=.001)
settings=lua.eval("require('hotw/uiSettings')")
assert settings.validate(table({})).animation.headPhysics is True
assert settings.validate(table({'animation':{'headPhysics':False}})).animation.headPhysics is False
# Seat instances share chassis acceleration, with independent spring state.
lua.globals().forward=vector([0,-1,0]);lua.globals().up=vector([0,0,1])
lua.globals().velocity=vector([0,0,0]);lua.globals().position=vector([0,0,0])
instances=[physics.new()for _ in range(2)]
for instance in instances:instance.update(lua.globals().vehicle,data,inverse,1/60,True,False)
for tick in range(1,61):
    lua.globals().velocity=vector([tick/60*2,-tick/60*5,0])
    results=[instance.update(lua.globals().vehicle,data,inverse,1/60,True,False)for instance in instances]
    np.testing.assert_allclose([results[0][i]for i in range(1,10)],[results[1][i]for i in range(1,10)],atol=0)
instances[0].reset();assert instances[1].diagnostics().source=='inertia'

# Release constant acceleration: decay toward neutral without bobble/overshoot.
instance=instances[1];last_pitch=last_roll=float('inf')
for tick in range(180):
    result=instance.update(lua.globals().vehicle,data,inverse,1/60,True,False)
    pitch=np.arcsin(-result[6]);roll=np.arctan2(-result[7],result[1])
    if tick>12:
        assert pitch<=0 and roll>=0
        assert abs(pitch)<=last_pitch+1e-12 and abs(roll)<=last_roll+1e-12
    last_pitch,last_roll=abs(pitch),abs(roll)
assert max(last_pitch,last_roll)<1e-12

# Severe spikes stay within angular limits and a long frame resets the spring.
for tick in range(60):
    lua.globals().velocity=vector([tick*1000,-tick*1000,0])
    result=instance.update(lua.globals().vehicle,data,inverse,1/60,True,False)
    assert abs(np.arcsin(-result[6]))<=.35+1e-12
    assert abs(np.arctan2(-result[7],result[1]))<=.3+1e-12
result=instance.update(lua.globals().vehicle,data,inverse,.3,True,False)
np.testing.assert_allclose([result[i]for i in range(1,10)],np.eye(3).ravel(),atol=1e-12)
print('PASS: arbitrary chassis/body frames, rigid neck/eyes and untouched limbs; no Bob sampling; independent seats; 30/60/144 FPS; critically damped settling, limits, pause, teleport and disable/editing.')
