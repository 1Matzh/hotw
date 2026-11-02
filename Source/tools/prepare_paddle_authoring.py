# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Sample the shipping paddle animations over the default steering pose."""
from pathlib import Path
import json, sys, hashlib
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua = LuaRuntime(unpack_returned_tuples=True)

def table(value):
    if isinstance(value, dict): return lua.table_from({k: table(v) for k, v in value.items()})
    if isinstance(value, list): return lua.table_from([table(v) for v in value])
    return value

lua.globals().readFile = lambda p: (root / 'mod' / p.lstrip('/')).read_text()
lua.globals().jsonReadFile = lambda p: table(json.loads((root / 'mod' / p.lstrip('/')).read_text()))
lua.execute("package.path=.....'/?.lua;'..package.path", str(root / 'mod/lua/common').replace('\\', '/'))
rig = lua.eval("require('hotw/fullBodyRig')")
spec = rig.prepare((root / 'mod/hotw/rigged/driver.dae').read_text())
meta = json.loads((root / 'mod/hotw/rigged/skeleton.json').read_text())
identity = table(np.eye(4).ravel().tolist())
phase = (meta['neutral']-1)/(meta['frames']-1)

def matrices(pose):
    return [[pose[i][n] for n in range(1,17)] for i in range(1,len(meta['bones'])+1)]

_, base = rig.pose(spec, phase, identity, None, None, 0)
data = {'schema': 1, 'bones': meta['bones'], 'sides': [spec.sides[i] for i in range(1,56)],
        'bind': matrices(spec.bind), 'base': matrices(base), 'clips': {},
        'sourceHash': hashlib.sha256((root/'mod/hotw/rigged/shifts.json').read_bytes()).hexdigest(),
        'frames': [1,31], 'fps': 30, 'runtimeDuration': .24, 'includesRuntimeEnvelope': True}
for side, clip in (('R','up'),('L','down')):
    poses = []
    for sample in range(31):
        state = {'L': {}, 'R': {}, side: {'clip': clip, 'duration': .24, 'time': .24*sample/30}}
        _, pose = rig.pose(spec, phase, identity, None, None, 0, None, None, None, None, table(state))
        poses.append(matrices(pose))
    data['clips'][side] = poses
folder = root / 'experiments/paddle-authoring'
folder.mkdir(parents=True, exist_ok=True)
(folder/'poses.json').write_text(json.dumps(data,separators=(',',':')),encoding='utf-8')
print('Sampled both paddle clips: 31 poses per hand, 55 runtime bones, original envelope and neutral steering.')
