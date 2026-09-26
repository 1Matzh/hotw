from pathlib import Path
import json
import sys
import xml.etree.ElementTree as E
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
def table(v):
    if isinstance(v,dict): return lua.table_from({k:table(x) for k,x in v.items()})
    if isinstance(v,list): return lua.table_from([table(x) for x in v])
    return v
lua.globals().readFile=lambda p:(root/'mod'/p.lstrip('/')).read_text()
lua.globals().jsonReadFile=lambda p:table(json.loads((root/'mod'/p.lstrip('/')).read_text()))
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
ik=lua.eval("require('hotw/clipIK')")
meta=json.loads((root/'mod/hotw/rigged/skeleton.json').read_text())
ns={'c':'http://www.collada.org/2005/11/COLLADASchema'}
base=E.parse(root/'mod/hotw/rigged/driver.dae').getroot()
def globals_for(xml):
    g=[]
    for b in meta['bones']:
        arr=xml.find(f'.//c:float_array[@id="{b["id"]}_anim_pose_array"]',ns)
        mats=np.fromstring(arr.text,sep=' ').reshape(100,4,4)
        g.append(g[b['parent']-1]@mats if b['parent'] else mats)
    return g
original=globals_for(base)
cfg={s:{'position':[0,0,0],'rotation':[0,0,0]} for s in ('L','R')}
zero,_=ik.build(table(cfg))
for a,b in zip(original,globals_for(E.fromstring(zero))): np.testing.assert_allclose(a,b,atol=2e-6)
cfg['L']['position']=[.012,-.008,.007]
cfg['R']['position']=[-.009,.004,.008]
cfg['R']['rotation']=[4,-3,6]
xml,report=ik.build(table(cfg)); out=E.fromstring(xml); fixed=globals_for(out)
for section in ('library_geometries','library_controllers'):
    assert E.tostring(base.find('c:'+section,ns))==E.tostring(out.find('c:'+section,ns)),section
names={b['name']:i for i,b in enumerate(meta['bones'])}
for side in ('L','R'):
    u,f,h=[names['DRIVER:RIG_'+p+'_'+side] for p in ('Arm','ForeArm','HAND')]
    # Shoulders remain authored; both segment lengths remain unchanged at every frame.
    np.testing.assert_allclose(fixed[u][:,:3,3],original[u][:,:3,3],atol=2e-6)
    for a,b in ((u,f),(f,h)):
        np.testing.assert_allclose(np.linalg.norm(fixed[a][:,:3,3]-fixed[b][:,:3,3],axis=1),np.linalg.norm(original[a][:,:3,3]-original[b][:,:3,3],axis=1),atol=2e-6)
    desired=original[h][49,:3,3]+cfg[side]['position']
    np.testing.assert_allclose(fixed[h][49,:3,3],desired,atol=2e-6)
    # Every reachable animation sample follows its authored hand trajectory plus the base-pose offset.
    for frame in range(100):
        q=original[h][frame,:3,:3]@np.linalg.inv(original[h][49,:3,:3])
        target=original[h][frame,:3,3]+q@cfg[side]['position']
        reach=np.linalg.norm(target-original[u][frame,:3,3])
        limit=np.linalg.norm(original[u][frame,:3,3]-original[f][frame,:3,3])+np.linalg.norm(original[f][frame,:3,3]-original[h][frame,:3,3])
        if reach<limit-1e-5: np.testing.assert_allclose(fixed[h][frame,:3,3],target,atol=2e-6)
assert np.isfinite(np.array(fixed)).all()
print('PASS: zero calibration, both IK chains, 100-frame trajectory, fixed shoulders, bone lengths and byte-equivalent mesh/weights.')
