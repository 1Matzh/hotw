# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Camera look signs, bounded smooth motion and independent native rig chains."""
from pathlib import Path
import json
import math
import sys
import numpy as np

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
def table(v):
    if isinstance(v,dict): return lua.table_from({k:table(x) for k,x in v.items()})
    if isinstance(v,list): return lua.table_from([table(x) for x in v])
    return v
lua.globals().readFile=lambda p:(root/'mod'/p.lstrip('/')).read_text(encoding='utf-8')
lua.globals().jsonReadFile=lambda p:table(json.loads((root/'mod'/p.lstrip('/')).read_text(encoding='utf-8')))
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
look=lua.eval("require('hotw/headLook')")
for interior in (False,True):
    for cameraFollow in (False,True):
        for viewFollow in (False,True):
            assert look.followEnabled(interior,cameraFollow,viewFollow)==(viewFollow if interior else cameraFollow)
renderer=(root/'mod/lua/common/hotw/fullBodyRenderer.lua').read_text()
assert 'headLook.followEnabled(interior,animation.headMovement,animation.headView)' in renderer
ui=(root/'mod/ui/ui-vue/mods/hotw/CalibrationMain.vue').read_text()
viewRow=next(line for line in ui.splitlines()if 'Follow first-person view'in line)
assert 'passenger='not in viewRow and 'animation.headView'in viewRow
assert 'headView'not in (root/'mod/lua/common/hotw/passengers.lua').read_text()
rig=lua.eval("require('hotw/fullBodyRig')")
ik=lua.eval("require('hotw/clipIK')")
# BeamNG supplies FFI vec3 in first-person, not a Lua table with metadata.
native_forward=lua.eval("require('ffi').new('struct {double x; double y; double z;}', {x=0,y=-1,z=0})")
native_look=look.update(native_forward,1/60,1)
assert native_look.yaw==native_look.pitch==0
# First-person uses the viewing direction even with the camera at the head.
# External views face the lens position regardless of the lens orientation.
forward=table(dict(x=0,y=-1,z=0));head=table([.1,.6,.01])
assert lua.eval('rawequal')(look.direction(True,forward,table(dict(x=10,y=10,z=10)),head),forward)
for camera,expected in [(dict(x=.1,y=-2,z=.01),[0,-2.6,0]),(dict(x=2.1,y=.6,z=.01),[2,0,0])]:
    v=look.direction(False,forward,table(camera),head)
    np.testing.assert_allclose([v.x,v.y,v.z],expected,atol=1e-12)
assert look.direction(False,forward,table(dict(x=.1,y=.6,z=.01)),head) is None
assert look.direction(False,forward,table(dict(x=.1,y=.6,z=1.01)),head) is None
for x in (-.1,-.001,0,.001,.1):
    assert look.direction(False,forward,table(dict(x=.1+x,y=3.6,z=.8)),head) is None
for yaw,weight in [(90,1),(105,.5),(119,.003259259259259259)]:
    a=math.radians(yaw)
    d=look.direction(False,forward,table(dict(x=.1+3*math.sin(a),y=.6-3*math.cos(a),z=.01)),head)
    assert abs(d.weight-weight)<1e-10
    look.reset()
    for _ in range(120):v=look.update(d,1/60,1)
    np.testing.assert_allclose(np.degrees([v.yaw,v.pitch]),[70*weight,0],atol=.002)
# Crossing directly behind the head cannot alternate between the yaw limits.
for n in range(300):
    d=look.direction(False,forward,table(dict(x=.1+(.01 if n%2 else -.01),y=3.6,z=1)),head)
    v=look.update(d,1/60,1)
assert v.yaw==v.pitch==0
def direction(yaw,pitch):
    y,p=map(math.radians,(yaw,pitch))
    return table(dict(x=math.sin(y)*math.cos(p),y=-math.cos(y)*math.cos(p),z=-math.sin(p)))
def settle(y,p,owner=1,fps=60):
    for _ in range(fps*2): result=look.update(direction(y,p),1/fps,owner)
    return np.degrees([result.yaw,result.pitch])
for y,p,expected in [(30,20,[30,20]),(-40,-20,[-40,-20]),(150,80,[70,45]),(-150,-80,[-70,-35])]:
    look.reset(); np.testing.assert_allclose(settle(y,p),expected,atol=.002)
# Same elapsed time gives the same response at 30, 60 and 144 FPS.
responses=[]
for fps in (30,60,144):
    look.reset(); previous=np.zeros(2)
    for _ in range(fps//6):
        v=look.update(direction(60,30),1/fps,1)
        current=np.array([v.yaw,v.pitch]);assert np.all(current>=previous)
        previous=current
    # Use an exact .5 s interval for all rates.
    look.reset()
    for _ in range(fps//2): v=look.update(direction(60,30),1/fps,1)
    responses.append([v.yaw,v.pitch])
np.testing.assert_allclose(responses,[responses[0]]*3,atol=1e-10)
look.reset(); v=look.update(direction(75,45),1/60,1)
assert 0<math.degrees(v.yaw)<7 and 0<math.degrees(v.pitch)<5
# A full side glance and return settle naturally without the slow final creep.
for fps in (30,60,144):
    glance=look.new()
    for _ in range(round(fps*.2)):v=glance.update(direction(70,0),1/fps,1)
    assert 67<=math.degrees(v.yaw)<=70
    previous=v.yaw
    for _ in range(round(fps*.25)):
        v=glance.update(direction(0,0),1/fps,1)
        assert 0<=v.yaw<=previous;previous=v.yaw
    assert math.degrees(v.yaw)<.6
    for _ in range(fps):v=glance.update(direction(0,0),1/fps,1)
    assert v.yaw==0
# Vehicle ownership resets momentum. Missing view data returns to neutral;
# repeated side reversals and camera pole directions stay finite and bounded.
settle(75,45)
v=look.update(direction(0,0),1/60,2);assert v.yaw==0 and v.pitch==0
for i in range(2000):
    v=look.update(direction(170 if (i//7)%2 else -170,89 if i%3 else -89),.016,2)
    assert -70<=math.degrees(v.yaw)<=70 and -35<=math.degrees(v.pitch)<=45
v=look.update(table(dict(x=0,y=0,z=1)),.016,2);assert math.isfinite(v.yaw+v.pitch)
for _ in range(120): v=look.update(None,1/60,2)
assert v.yaw==v.pitch==0

calibrated,_=ik.build(table({s:{'position':[0,0,0],'rotation':[0,0,0]} for s in ('L','R')}))
spec=rig.prepare(calibrated)
meta=json.loads((root/'mod/hotw/motion/skeleton.json').read_text(encoding='utf-8'))
def matrix(v): return np.array([v[i] for i in range(1,17)]).reshape(4,4)
ident=table(np.eye(4).ravel().tolist())
neck=spec.names['motion.neck'];head=spec.names['motion.head']
rest=[matrix(spec.rest[i+1]) for i in range(len(meta['bones']))]
for frame in (0,.5,1):
    _,base=rig.pose(spec,frame,ident,None,None,0)
    for yaw,pitch in [(60,30),(-60,-25),(75,45),(0,0)]:
        look.reset();settle(yaw,pitch)
        v=look.update(direction(yaw,pitch),1/60,1)
        locals_,world=rig.pose(spec,frame,ident,None,None,0,None,None,v)
        for i,b in enumerate(meta['bones'],1):
            actual=matrix(world[i]);parent=matrix(world[b['parent']]) if b['parent'] else np.eye(4)
            np.testing.assert_allclose(parent@matrix(locals_[i]),actual,atol=2e-7)
            np.testing.assert_allclose(matrix(spec.rest[i]),rest[i-1],atol=0)
            if i not in (neck,head)and not b['name'].startswith('motion.eye.'):np.testing.assert_allclose(actual,matrix(base[i]),atol=0)
            elif b['name'].startswith('motion.eye.'):np.testing.assert_allclose(matrix(locals_[i]),matrix(spec.eyes.rows[b['name'][-1]].localPose),atol=2e-7)
        n,h=matrix(world[neck]),matrix(world[head])
        np.testing.assert_allclose(n[:3,3],rest[neck-1][:3,3],atol=0)
        np.testing.assert_allclose(np.linalg.norm(h[:3,3]-n[:3,3]),np.linalg.norm(rest[head-1][:3,3]-rest[neck-1][:3,3]),atol=1e-10)
        # Inspect the head's actual facing, including its authored bind pose.
        # A level target must be level, not the old extra ~16-degree up-tilt.
        delta=h[:3,:3]@np.linalg.inv(rest[head-1][:3,:3])
        facing=h[:3,:3]@np.array([0,-1,0])
        actual_yaw=math.degrees(math.atan2(facing[0],-facing[1]))
        actual_pitch=math.degrees(math.atan2(-facing[2],np.linalg.norm(facing[:2])))
        np.testing.assert_allclose([actual_yaw,actual_pitch],[np.clip(yaw,-70,70),pitch],atol=.002)
        np.testing.assert_allclose(delta.T@delta,np.eye(3),atol=1e-10)
print('PASS: head look follows camera signs with bounded, frame-independent smoothing; neck attachment, rest pose, arms and legs remain intact.')

for tilt in (-30,-15,0,15,30):
    look.reset()
    for _ in range(120):v=look.update(None,1/60,1,tilt)
    np.testing.assert_allclose(np.degrees([v.yaw,v.pitch]),[0,-tilt],atol=.002)
for y,p,r in ((0,0,0),(20,15,10),(-20,-15,-10)):
    y,p,r=np.radians([y,p,r])
    z=np.array([[np.cos(y),-np.sin(y),0],[np.sin(y),np.cos(y),0],[0,0,1]])
    x=np.array([[1,0,0],[0,np.cos(p),-np.sin(p)],[0,np.sin(p),np.cos(p)]])
    roll=np.array([[np.cos(r),0,np.sin(r)],[0,1,0],[-np.sin(r),0,np.cos(r)]])
    body=z@x@roll
    facing=body.T@np.array([0,-1,0]);up=body.T@np.array([0,0,1])
    look.reset()
    for _ in range(120):v=look.update(table(dict(zip(('x','y','z'),facing))),1/60,1,0)
    v.up=table(up.tolist())
    _,pose=rig.pose(spec,.5,ident,None,None,0,None,None,v)
    head_rotation=body@matrix(pose[head])[:3,:3]
    np.testing.assert_allclose(head_rotation@np.array([0,-1,0]),[0,-1,0],atol=.0001)
    np.testing.assert_allclose(head_rotation@np.array([0,0,1]),[0,0,1],atol=.0001)
print('PASS: head tilt signs with tracking disabled; straight mode compensates Body yaw/pitch/roll and faces vehicle forward/up.')

# Both switches can stay on. Camera elevation must not pitch a level head,
# including a Body that has been tilted/rotated by the user.
for body in (np.eye(3),body):
    car_forward=body.T@np.array([0,-1,0]);car_up=body.T@np.array([0,0,1])
    f=table(dict(zip(('x','y','z'),car_forward)));u=table(dict(zip(('x','y','z'),car_up)))
    for follow in (False,True):
        for yaw in (-70,-25,0,25,70):
            previous=None
            for elevation in (-75,0,75):
                y,p=np.radians([yaw,elevation])
                world=np.array([np.sin(y)*np.cos(p),-np.cos(y)*np.cos(p),-np.sin(p)])
                d=table(dict(zip(('x','y','z'),body.T@world)))
                target=look.select(d,f,u,follow,True)
                look.reset()
                for _ in range(120):v=look.update(target,1/60,1,0)
                v.up=table(car_up.tolist());v.tilt=0
                _,pose=rig.pose(spec,.5,ident,None,None,0,None,None,v)
                r=body@matrix(pose[head])[:3,:3];actual=r@np.array([0,-1,0])
                np.testing.assert_allclose(actual[2],0,atol=1e-7)
                np.testing.assert_allclose(r@np.array([0,0,1]),[0,0,1],atol=1e-7)
                if previous is not None:np.testing.assert_allclose(actual,previous,atol=1e-7)
                if not follow:np.testing.assert_allclose(actual,[0,-1,0],atol=.0001)
                elif yaw!=0:assert actual[0]*yaw>0,'Combined mode failed to follow sideways'
                previous=actual
                # A static tilt is independent of camera elevation.
                v.tilt=math.radians(12)
                _,pose=rig.pose(spec,.5,ident,None,None,0,None,None,v)
                facing=body@matrix(pose[head])[:3,:3]@np.array([0,-1,0])
                np.testing.assert_allclose(facing[2],np.sin(math.radians(12)),atol=1e-7)
    d=direction(20,25)
    assert look.select(d,f,u,False,False) is None
    assert lua.eval('rawequal')(look.select(d,f,u,True,False),d),'Free tracking lost vertical camera motion'
    straight=look.select(None,f,u,True,True)
    np.testing.assert_allclose([straight.x,straight.y,straight.z],car_forward,atol=1e-7)
print('PASS: external camera combinations; straight mode tracks yaw only, remains level through camera elevation/rotated Body, preserves tilt and rear-camera rest.')

# Run the driver's production look block to cover switches between camera modes.
driver_block=renderer[renderer.index('  local follow=headLook.followEnabled'):renderer.index('  handbrake.bind')]
driver_look=lua.execute('''
local headLook=require('hotw/headLook').new()
local function vector(x,y,z) return {x=x,y=y,z=z} end
local inverse=setmetatable({}, {__mul=function(_,v) return v end})
local vehicle={getDirectionVector=function()return vector(0,-1,0)end,
    getDirectionVectorUp=function()return vector(0,0,1)end,getID=function()return 1 end}
local spec={rest={{0,0,0}},names={['motion.head']=1}}
local m={pos=function(head)return head end}
return function(interior,forward,camera,animation)
local dt=1/60
'''+driver_block+'''
return look
end
''')
for interior,view,straight,expected_pitch in (
    (True,True,True,30),(True,True,True,-22),(False,True,True,0),
    (True,False,True,0),(True,False,False,0),(False,False,False,30),
):
    pitch=-22 if expected_pitch<0 else 30
    target=direction(20,pitch)
    options=table(dict(headView=view,headStraight=straight,headMovement=True,headTilt=0))
    for _ in range(120):v=driver_look(interior,target,target,options)
    _,pose=rig.pose(spec,.5,ident,None,None,0,None,None,v)
    facing=matrix(pose[head])[:3,:3]@np.array([0,-1,0])
    np.testing.assert_allclose(math.degrees(math.atan2(-facing[2],np.linalg.norm(facing[:2]))),expected_pitch,atol=.002)
print('PASS: driver camera follows vertical look with both settings on and restores straight mode when leaving first person.')
