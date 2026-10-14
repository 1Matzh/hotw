"""Exact toe contact and restrained, ankle-led seated leg poses."""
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
    _,pose=rig.pose(spec,.5,identity,None,None,0,0,table({side:{'ankle':parked.ravel().tolist(),'resting':True}}))
    knee=matrix(pose[spec.legs[side].knee])[:3,3]
    base=matrix(spec.rest[spec.legs[side].knee])[:3,3]
    assert abs(knee[0]-base[0])<=.030001,'No-clutch rest must not spread the left leg'
    assert knee[2]>=base[2]-1e-7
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
            original_hip=matrix(spec.rest[hip])[:3,3]
            original_knee=matrix(spec.rest[knee])[:3,3]
            original_ankle=matrix(spec.rest[ankle])[:3,3]
            actual_knee=matrix(pose[knee])[:3,3]
            assert actual_knee[2]>=original_knee[2]-1e-7,'Knee dropped below its seated baseline'
            frame=matrix(pose[ankle]);contact=spec.feet[side]
            np.testing.assert_allclose(frame[:3,3]+frame[:3,:3]@vector(contact.position),position,atol=1e-7)
            np.testing.assert_allclose(frame[:3,:3]@vector(contact.up),np.array(pad['normal'])/np.linalg.norm(pad['normal']),atol=1e-6)
            parent=matrix(pose[knee]);np.testing.assert_allclose(parent@matrix(locals_[ankle]),frame,atol=1e-7)
            assert original_knee[2]-1e-7<=actual_knee[2]<=original_knee[2]+.020001,'Knee must remain near its seated height'
            assert abs(actual_knee[1]-original_knee[1])<=.025001,'Thigh moved too far from its seated depth'
            assert abs(actual_knee[0]-original_knee[0])<=.030001,'Leg spread far outside its original seated stance'
            assert all(np.isfinite(matrix(pose[i])).all() for i in (hip,knee,ankle))
        cases+=1
print(f'PASS: {cases} pedal poses; exact toe contact, fixed hips, bounded seated knees, original 55 bones.')

# A foot moved toward the seated hip must fold the knee upward, rather than
# leaving the calf hanging beyond the ankle. Resting feet keep their pose.
for side in ('L','R'):
    indices=spec.legs[side]
    h=matrix(spec.rest[indices.hip])[:3,3]
    k=matrix(spec.rest[indices.knee])[:3,3]
    rest=matrix(spec.rest[indices.ankle])
    other='R' if side=='L' else 'L'
    last=None
    for amount in np.linspace(0,.2,41):
        foot=rest.copy();foot[:3,3]+=(h-rest[:3,3])/np.linalg.norm(h-rest[:3,3])*amount
        feet=table({side:{'ankle':foot.ravel().tolist()},other:{'ankle':matrix(spec.rest[spec.legs[other].ankle]).ravel().tolist(),'resting':True}})
        _,pose=rig.pose(spec,.5,identity,None,None,0,0,feet)
        knee=matrix(pose[indices.knee])[:3,3]
        if last is not None: assert np.linalg.norm(knee-last)<.01,'Knee snapped during a continuous foot adjustment'
        last=knee
        for part in ('hip','knee','ankle','toe'):
            np.testing.assert_allclose(matrix(pose[spec.legs[other][part]]),matrix(spec.rest[spec.legs[other][part]]),atol=1e-7)
    assert k[2]<last[2]<=k[2]+.020001,'Closer foot must only raise the knee slightly'
print('PASS: closer feet fold both knees upward continuously; the other resting leg stays unchanged.')

# Accelerator/brake motion must move the knee to the same side as the ankle,
# not keep it at the outer seated pole. This also covers the clutch foot.
for side in ('L','R'):
    indices=spec.legs[side];rest=matrix(spec.rest[indices.ankle])
    lateral=vector(spec.lateral);other='R' if side=='L' else 'L'
    previous=None
    samples=[]
    for shift in np.linspace(-.15,.15,61):
        foot=rest.copy();foot[:3,3]+=lateral*shift
        feet=table({side:{'ankle':foot.ravel().tolist()}})
        _,pose=rig.pose(spec,.5,identity,None,None,0,0,feet)
        actual=matrix(pose[indices.knee])[:3,3]
        samples.append(actual@lateral)
        if previous is not None: assert np.linalg.norm(actual-previous)<.01,'Knee snapped while moving between pedals'
        previous=actual
        np.testing.assert_allclose(matrix(pose[indices.hip])[:3,3],matrix(spec.rest[indices.hip])[:3,3],atol=1e-7)
        assert actual[2]>=matrix(spec.rest[indices.knee])[2,3]-1e-7
    assert np.all(np.diff(samples)>=-1e-7),'Knee did not follow the ankle in the same lateral direction'
    assert .04<samples[-1]-samples[0]<.061,'Knee must follow modestly, close to its original seated stance'
print('PASS: both knees follow lateral pedal changes continuously, with fixed hips and preserved seated height.')

targets=lua.eval("require('hotw/pedalTargets')")
# Independently check the driver's reference: brake toe faces straight
# ahead; accelerating points outward from the same heel support. A rigid shoe can
# shift its heel slightly to reach different pedal heights/spacings.
sole=spec.feet.R
length=np.linalg.norm(vector(sole.position)-vector(sole.heel))
assert .18<length<.32
for separation in (.08,.12,.16):
    for height in (0,.025,.05):
        gas={'position':[-.18,-.47,-.18],'normal':[0,1,0],'forward':[0,0,1]}
        brake={'position':[-.18+separation,-.47,-.18+height],'normal':[0,1,0],'forward':[0,0,1]}
        a,b=table(gas),table(brake)
        targets.pivot(a,b,table([0,0,1]),table([0,-1,0]),length)
        np.testing.assert_allclose(vector(b.forward)[0],0,atol=1e-7)
        assert vector(a.forward)[0]<-.03,'Accelerator toe must turn outward from the brake heel support'
        previous=None;initial=None
        for phase in np.linspace(0,1,61):
            position=(1-phase)*np.array(gas['position'])+phase*np.array(brake['position'])
            forward=(1-phase)*vector(a.forward)+phase*vector(b.forward)
            normal=(1-phase)*vector(a.normal)+phase*vector(b.normal)
            pad=table({'position':position.tolist(),'forward':forward.tolist(),'normal':normal.tolist()})
            foot=matrix(rig.footFrame(spec,'R',pad))
            toe=foot[:3,3]+foot[:3,:3]@vector(sole.position)
            heel=foot[:3,3]+foot[:3,:3]@vector(sole.heel)
            np.testing.assert_allclose(toe,position,atol=1e-7)
            assert heel[1]>toe[1]+.03,'Heel must remain behind the toe vertically/pitch'
            assert heel[2]<toe[2]-.04,'Heel must remain below the toe'
            yaw=np.rad2deg(np.arctan2(-(foot[:3,:3]@vector(sole.forward))[0],-(foot[:3,:3]@vector(sole.forward))[1]))
            assert abs(yaw)<=25.0001,'Accelerator forced the foot beyond its modest yaw limit'
            _,pose=rig.pose(spec,.5,identity,None,None,0,0,table({'R':{'ankle':foot.ravel().tolist()}}))
            knee=matrix(pose[spec.legs.R.knee])[:3,3]
            if initial is None:initial=knee.copy()
            assert knee[2]>=matrix(spec.rest[spec.legs.R.knee])[2,3]-1e-7
            hip=matrix(pose[spec.legs.R.hip])[:3,3];ankle=foot[:3,3]
            rest_k=matrix(spec.rest[spec.legs.R.knee])[:3,3]
            assert rest_k[2]-1e-7<=knee[2]<=rest_k[2]+.020001,'Automatic pedals raised the knee too far'
            if previous is not None:assert np.linalg.norm(knee-previous)<.01
            previous=knee
        np.testing.assert_allclose(heel[0],toe[0],atol=1e-7)
        assert previous[0]>initial[0]+.005,'Knee failed to follow the braking foot inward'
print('PASS: shared heel stance, straight brake, diagonal accelerator, correct pitch and modest continuous knee follow.')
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
