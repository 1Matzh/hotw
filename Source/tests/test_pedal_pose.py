"""Direct pedal contact, seated knees with bounded lateral response, no auxiliary bones."""
from pathlib import Path
import json,sys
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
def table(value):
    if isinstance(value,dict):return lua.table_from({k:table(v) for k,v in value.items()})
    if isinstance(value,list):return lua.table_from([table(v) for v in value])
    return value
lua.globals().readFile=lambda path:(root/'mod'/path.lstrip('/')).read_text()
lua.globals().jsonReadFile=lambda path:table(json.loads((root/'mod'/path.lstrip('/')).read_text()))
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
rig=lua.eval("require('hotw/fullBodyRig')")
spec=rig.prepare((root/'mod/hotw/rigged/driver.dae').read_text())
assert len(spec.nodes)==55
assert not json.loads((root/'mod/hotw/rigged/fullbody.json').read_text()).get('calfHelpers')
def matrix(value):return np.array([value[n] for n in range(1,17)]).reshape(4,4)
def vector(value):return np.array([value[n] for n in range(1,4)])
pads=json.loads((root/'mod/hotw/pedalContacts.json').read_text())['pedals']
identity=table(np.eye(4).ravel().tolist())
for side in ('L','R'):
    rest=matrix(spec.rest[spec.legs[side].ankle])
    np.testing.assert_allclose(matrix(rig.restFoot(spec,side,identity,True)),rest,atol=1e-7)
    parked=matrix(rig.restFoot(spec,side,identity,False))
    expected=rest[:3,3]+(vector(spec.lateral)*.12 if side=='L' else 0)
    np.testing.assert_allclose(parked[:3,3],expected,atol=1e-7)
    np.testing.assert_allclose(parked[:3,:3],rest[:3,:3],atol=1e-7)
cases=0
for name,pad in pads.items():
    for position in ([-.15,-.45,-.25],[-.02,-.48,-.31],[-.3,-.7,-.5]):
        target={'position':position,'normal':pad['normal'],'forward':pad['forward']}
        feet=table({'L':target,'R':target})
        locals_,pose=rig.pose(spec,.5,identity,None,None,0,0,feet)
        for side in ('L','R'):
            indices=spec.legs[side]
            hip,knee,ankle=indices.hip,indices.knee,indices.ankle
            np.testing.assert_allclose(matrix(pose[hip])[:3,3],matrix(spec.rest[hip])[:3,3],atol=1e-7)
            knee_delta=matrix(pose[knee])[:3,3]-matrix(spec.rest[knee])[:3,3]
            lateral=vector(spec.lateral)
            amount=knee_delta@lateral
            assert abs(amount)<=.060001
            np.testing.assert_allclose(knee_delta-lateral*amount,0,atol=1e-7)
            frame=matrix(pose[ankle]);contact=spec.feet[side]
            np.testing.assert_allclose(frame[:3,3]+frame[:3,:3]@vector(contact.position),position,atol=1e-7)
            np.testing.assert_allclose(frame[:3,:3]@vector(contact.up),np.array(pad['normal'])/np.linalg.norm(pad['normal']),atol=1e-6)
            parent=matrix(pose[knee]);np.testing.assert_allclose(parent@matrix(locals_[ankle]),frame,atol=1e-7)
        cases+=1
print(f'PASS: {cases} direct pedal poses; exact sole contact, fixed hips, bounded lateral knees, original 55 bones.')

targets=lua.eval("require('hotw/pedalTargets')")
rng=np.random.default_rng(39)
for case in range(120):
    up=rng.normal(size=3);up/=np.linalg.norm(up)
    forward=rng.normal(size=3);forward-=up*(up@forward);forward/=np.linalg.norm(forward)
    basis=np.column_stack((np.cross(forward,up),forward,up))
    anchor=rng.uniform(-.4,.4,3);offset=rng.uniform(-.2,.2,3);angles=rng.uniform(-120,120,3)
    a,b,c=np.deg2rad(angles)
    rx=np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]])
    ry=np.array([[np.cos(b),0,np.sin(b)],[0,1,0],[-np.sin(b),0,np.cos(b)]])
    rz=np.array([[np.cos(c),-np.sin(c),0],[np.sin(c),np.cos(c),0],[0,0,1]])
    expected=basis@rz@ry@rx
    adjusted=targets.adjust(table({'position':anchor.tolist(),'forward':forward.tolist(),'normal':up.tolist()}),table({'position':offset.tolist(),'rotation':angles.tolist()}))
    np.testing.assert_allclose(vector(adjusted.position),anchor+basis@offset,atol=1e-7)
    np.testing.assert_allclose(vector(adjusted.forward),expected[:,1],atol=1e-7)
    np.testing.assert_allclose(vector(adjusted.normal),expected[:,2],atol=1e-7)
    for side in ('L','R'):
        foot=matrix(rig.footFrame(spec,side,adjusted));contact=spec.feet[side]
        np.testing.assert_allclose(foot[:3,3]+foot[:3,:3]@vector(contact.position),anchor+basis@offset,atol=1e-7)
        np.testing.assert_allclose(foot[:3,:3]@vector(contact.up),expected[:,2],atol=1e-7)
        np.testing.assert_allclose(foot[:3,:3]@vector(contact.forward),expected[:,1],atol=1e-6)
print('PASS: 120 arbitrary editor rotations and offsets preserve exact toe anchoring on both feet.')
