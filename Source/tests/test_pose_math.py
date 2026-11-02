# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Affine pose math against NumPy, including scaled/sheared animation frames."""
from pathlib import Path
import sys
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
lua.execute("package.path=.....'/?.lua;'..package.path",str(root/'mod/lua/common').replace('\\','/'))
m=lua.eval("require('hotw/clipIK').rigMath")
rng=np.random.default_rng(210)
def table(a):return lua.table_from(a.ravel().tolist())
def array(t):return np.array([t[i] for i in range(1,17)]).reshape(4,4)
for i in range(1000):
    a=np.eye(4);b=np.eye(4)
    a[:3,:3]+=rng.normal(0,.35,(3,3));b[:3,:3]+=rng.normal(0,.35,(3,3))
    if abs(np.linalg.det(a[:3,:3]))<.01:continue
    a[:3,3]=rng.normal(0,4,3);b[:3,3]=rng.normal(0,4,3)
    np.testing.assert_allclose(array(m.compose(table(a),table(b))),a@b,atol=1e-11)
    np.testing.assert_allclose(array(m.relative(table(a),table(b))),np.linalg.inv(a)@b,atol=1e-10)
print('PASS: 1000 affine composition/inverse cases preserve translated, scaled and sheared poses.')
