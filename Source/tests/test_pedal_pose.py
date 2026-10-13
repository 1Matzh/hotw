"""Direct pedal contact, original seated thighs/knees, no auxiliary bones."""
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
cases=0
for name,pad in pads.items():
    for position in ([-.15,-.45,-.25],[-.02,-.48,-.31],[-.3,-.7,-.5]):
        target={'position':position,'normal':pad['normal'],'forward':pad['forward']}
        feet=table({'L':target,'R':target})
        locals_,pose=rig.pose(spec,.5,identity,None,None,0,0,feet)
        for side in ('L','R'):
            indices=spec.legs[side]
            hip,knee,ankle=indices.hip,indices.knee,indices.ankle
            np.testing.assert_allclose(matrix(pose[hip]),matrix(spec.rest[hip]),atol=1e-7)
            np.testing.assert_allclose(matrix(pose[knee])[:3,3],matrix(spec.rest[knee])[:3,3],atol=1e-7)
            frame=matrix(pose[ankle]);contact=spec.feet[side]
            np.testing.assert_allclose(frame[:3,3]+frame[:3,:3]@vector(contact.position),position,atol=1e-7)
            np.testing.assert_allclose(frame[:3,:3]@vector(contact.up),np.array(pad['normal'])/np.linalg.norm(pad['normal']),atol=1e-6)
            parent=matrix(pose[knee]);np.testing.assert_allclose(parent@matrix(locals_[ankle]),frame,atol=1e-7)
        cases+=1
print(f'PASS: {cases} direct pedal poses; exact sole contact, fixed thighs/knees, original 55 bones.')
