# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Shared eye skeleton, neutral skinning, rotation-only gaze and actor isolation."""
from pathlib import Path
import sys,json,math,xml.etree.ElementTree as E
import numpy as np
root=Path(__file__).resolve().parents[1];mod=root/'mod'
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
def table(v):
    if isinstance(v,dict):return lua.table_from({k:table(x)for k,x in v.items()})
    if isinstance(v,(list,tuple)):return lua.table_from([table(x)for x in v])
    return v
lua.globals().readFile=lambda p:(mod/p.lstrip('/')).read_text(encoding='utf-8')
lua.globals().jsonReadFile=lambda p:table(json.loads((mod/p.lstrip('/')).read_text(encoding='utf-8')))
lua.execute("package.path=.....'/?.lua;'..package.path",str(mod/'lua/common').replace('\\','/'))
rig=lua.eval("require('hotw/fullBodyRig')");eye=lua.eval("require('hotw/eyeLook')")
clip=(mod/'hotw/motion/driver.dae').read_text(encoding='utf-8');meta=json.loads((mod/'hotw/motion/skeleton.json').read_text())
assert len(meta['bones'])==57 and [b['id']for b in meta['bones']]==['joint_'+str(i)for i in range(57)]
assert all(b['parent']==5 for b in meta['bones'][-2:])
q=lambda t:'{http://www.collada.org/2005/11/COLLADASchema}'+t
profiles=json.loads((mod/'hotw/eyeRig.json').read_text())['characters']
catalog=json.loads((mod/'hotw/characters.json').read_text())['characters']
def matrix(v):return np.array([v[i]for i in range(1,17)]).reshape(4,4)
def pose_copy(spec):return table([matrix(spec.rest[i]).ravel().tolist()for i in range(1,58)])
for char in catalog:
    c=char['id'];doc=E.parse(mod/char['model'].lstrip('/')).getroot()
    ids={n.get('id'):n for n in doc.iter()if n.get('id')}
    if not char.get('nativeReady'):
        assert 'joint_55'in ids and 'joint_56'in ids
        assert any(n.get('id')=='joint_55'for n in ids['joint_4'])and any(n.get('id')=='joint_56'for n in ids['joint_4'])
    spec=rig.prepare(clip,char['feet'],None,c);head=spec.names['motion.head'];out=pose_copy(spec);h=matrix(out[head])
    if c=='senna':
        assert profiles[c]['enabled'] is False
        assert not any('eye_'in g.get('id','')for g in doc.iter(q('geometry')))
        for vw in doc.iter(q('vertex_weights')):
            controller=next(x for x in doc.iter(q('skin'))if vw in list(x))
            names=controller.find('.//'+q('Name_array')).text.split()
            pairs=np.fromstring(vw.find(q('v')).text,sep=' ',dtype=int).reshape(-1,2)
            assert not any(names[int(i)]in {'joint_55','joint_56'}for i in pairs[:,0])
    active=profiles.get(c,{}).get('enabled');state=eye.new(2);before=[matrix(out[i])for i in range(1,56)]
    for k in range(180):state.apply(spec,out,table({'x':1.,'y':-1.,'z':1.}),None,True,1/60,123,1/60)
    for i,a in enumerate(before,1):np.testing.assert_array_equal(a,matrix(out[i]))
    for side in ('L','R'):
        idx=spec.eyes.rows[side].index;local=np.linalg.solve(h,matrix(out[idx]));base=matrix(spec.eyes.rows[side].localPose)
        np.testing.assert_allclose(local[:3,3],base[:3,3],atol=1e-12)
        np.testing.assert_allclose(local[:3,:3].T@local[:3,:3],np.eye(3),atol=1e-12)
        if not active:np.testing.assert_allclose(local,base,atol=1e-12)
        else:assert np.linalg.norm(local[:3,:3]-base[:3,:3])>.01
    # Idle moves only the eye rotations and stays subtle over multiple holds.
    values=[]
    for k in range(650):
        state.apply(spec,out,None,None,False,1/60,123,1/60)
        if k>180:values.append([state.diagnostics().L.yaw,state.diagnostics().L.pitch])
    if active:
        assert np.ptp(np.array(values)[:,0])>1
        assert np.max(abs(np.array(values)[:,0]))<=3.801 and np.max(abs(np.array(values)[:,1]))<=1.101
    # Disabling after live gaze immediately restores the authored local pose,
    # including while paused, without touching the head or other bones.
    before=[matrix(out[i]).copy()for i in range(1,56)]
    for follow in (True,False):
        for k in range(3):
            state.apply(spec,out,table({'x':1.,'y':-1.,'z':1.}),None,follow,0,123,0,False)
            assert not state.diagnostics().enabled and not state.diagnostics().following
            for side in ('L','R'):
                idx=spec.eyes.rows[side].index
                np.testing.assert_allclose(np.linalg.solve(h,matrix(out[idx])),matrix(spec.eyes.rows[side].localPose),atol=1e-12)
                assert state.diagnostics()[side].yaw==0 and state.diagnostics()[side].pitch==0
    for i,a in enumerate(before,1):np.testing.assert_array_equal(a,matrix(out[i]))
    for k in range(180):state.apply(spec,out,None,None,False,1/60,123,1/60,True)
    assert state.diagnostics().enabled==active
    if active:assert abs(state.diagnostics().L.yaw)>.01
    print('PASS:',c,'shared eye nodes, fixed pivots, protected face/limbs,', 'active gaze'if active else'unweighted eye placeholders')
# The optical axes use their initial forward direction. Aim remains correct
# after head motion and the eye centers do not converge to the head origin.
spec=rig.prepare(clip,'/hotw/characters/ada/feet.json',None,'ada');out=pose_copy(spec);h=matrix(out[spec.eyes.head]);state=eye.new(0)
local_target=np.array([.10,-1,.05,1]);target=h@local_target
camera=table(dict(zip(('x','y','z'),target[:3])))
for k in range(180):state.apply(spec,out,camera,None,True,1/60,1,1/60)
for side in ('L','R'):
    a=matrix(out[spec.eyes.rows[side].index]);forward=a[:3,:3]@np.array([0,-1,0]);wanted=target[:3]-a[:3,3];wanted/=np.linalg.norm(wanted)
    np.testing.assert_allclose(forward,wanted,atol=1e-6)
# Interior gaze uses a direction rather than a camera point.
direction=h[:3,:3]@np.array([.1,-1,.05]);direction/=np.linalg.norm(direction)
for k in range(180):state.apply(spec,out,None,table(dict(zip(('x','y','z'),direction))),True,1/60,1,1/60)
for side in ('L','R'):
    a=matrix(out[spec.eyes.rows[side].index]);np.testing.assert_allclose(a[:3,:3]@np.array([0,-1,0]),direction,atol=1e-6)
# Two passengers sharing the same character/spec must own separate gaze state.
a,b=eye.new(1),eye.new(4);pa,pb=pose_copy(spec),pose_copy(spec)
for k in range(200):a.apply(spec,pa,None,None,False,1/60,9,1/60);b.apply(spec,pb,None,None,False,1/60,9,1/60)
assert abs(a.diagnostics().L.yaw-b.diagnostics().L.yaw)>.1
still=matrix(pa[spec.eyes.rows.L.index]).copy()
for k in range(20):a.apply(spec,pa,None,None,False,0,9,0)
np.testing.assert_array_equal(still,matrix(pa[spec.eyes.rows.L.index]))
print('PASS: initial optical axes, camera convergence, fixed local translations, pause and independent passenger gaze.')
results=[]
for fps in (30,60,120):
    state=eye.new(0);out=pose_copy(spec)
    yaw=math.radians(15);direction=h[:3,:3]@np.array([math.sin(yaw),-math.cos(yaw),0])
    for _ in range(round(fps/15)):
        state.apply(spec,out,None,table(dict(zip(('x','y','z'),direction))),True,1/fps,1,1/fps)
    results.append(state.diagnostics().L.yaw)
    assert 14.7<results[-1]<15,('Slow gaze transition',fps,results[-1])
np.testing.assert_allclose(results,results[0],atol=1e-8)
print('PASS: rapid eye transitions settle within 67 ms at 30/60/120 fps; hold timing remains independent.')
