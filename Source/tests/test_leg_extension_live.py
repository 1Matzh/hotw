# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Repeated slider updates must keep working with the live pose buffers."""
from pathlib import Path
import json, sys
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
def table(value):
    if isinstance(value,dict):return lua.table_from({k:table(v)for k,v in value.items()})
    if isinstance(value,list):return lua.table_from([table(v)for v in value])
    return value
lua.globals().jsonReadFile=lambda p:table(json.loads((root/'mod'/p.lstrip('/')).read_text()))
lua.globals().readFile=lambda p:(root/'mod'/p.lstrip('/')).read_text()
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
rig=lua.eval("require('hotw/fullBodyRig')")
def matrix(v):return np.array([v[i]for i in range(1,17)]).reshape(4,4)
source=(root/'mod/hotw/rigged/driver.dae').read_text()
identity=table(np.eye(4).ravel().tolist())
for frozen,offset in ((False,.04),(True,.04),(False,.5),(True,.5)):
    spec=rig.prepare(source);workspace=rig.workspace()
    rest=[matrix(v).copy()for _,v in sorted(spec.rest.items())]
    foot=matrix(spec.rest[spec.legs.R.ankle]);foot[1,3]-=offset
    results={}
    for amount in (0,1,.25,.8,0,1,.25,0):
        feet=table({side:{'ankle':(foot if side=='R'else matrix(spec.rest[spec.legs.L.ankle])).ravel().tolist()}for side in ('L','R')})
        rig.freezeFeet(spec,feet,identity,not frozen,False)
        for _ in range(3):
            _,pose=rig.pose(spec,.5,identity,None,None,0,0,feet,None,workspace,None,None,None,False,table({'legExtension':amount}))
        knee=matrix(pose[spec.legs.R.knee])[:3,3].copy()
        if amount in results:np.testing.assert_allclose(knee,results[amount],atol=1e-7,err_msg='Repeated extension stopped responding')
        results[amount]=knee
        for i,expected in enumerate(rest,1):np.testing.assert_allclose(matrix(spec.rest[i]),expected,atol=1e-7,err_msg='Live pose mutated the rest skeleton')
    assert np.linalg.norm(results[0]-results[1])>offset*.08,'Extension did not affect a nearby foot target'
print('PASS: repeated leg extension updates with reused live buffers, frozen/animated pedals, unchanged rest skeleton.')
