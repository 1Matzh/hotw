# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Python: snapshot existing blends and seed a flat-palm horn pose with runtime IK."""
from pathlib import Path
import hashlib
import json
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / 'experiments/horn-authoring'
SOURCE = ROOT / 'animations/HOTW_Shift_Transition/HOTW_Shift_Transition_Both_Hands.blend'
TARGET = ROOT / 'animations/HOTW_Horn/HOTW_Horn_Right_Hand.blend'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    FOLDER.mkdir(parents=True, exist_ok=True)
    baseline = FOLDER / 'original-blends-sha256.json'
    if baseline.exists():
        hashes = json.loads(baseline.read_text(encoding='utf-8'))
        for relative, expected in hashes.items():
            assert sha(ROOT.parent / relative) == expected, ('Existing blend changed', relative)
    else:
        hashes = {p.relative_to(ROOT.parent).as_posix(): sha(p)
                  for p in sorted(ROOT.parent.rglob('*.blend')) if p != TARGET}
        baseline.write_text(json.dumps(hashes, indent=2), encoding='utf-8')

    sys.path.insert(0, str(ROOT / 'tools/vendor'))
    from lupa.luajit21 import LuaRuntime
    lua = LuaRuntime(unpack_returned_tuples=True)

    def table(value):
        if isinstance(value, dict):
            return lua.table_from({k: table(v) for k, v in value.items()})
        if isinstance(value, list):
            return lua.table_from([table(v) for v in value])
        return value

    lua.globals().readFile = lambda p: (ROOT / 'mod' / p.lstrip('/')).read_text()
    lua.globals().jsonReadFile = lambda p: table(json.loads((ROOT / 'mod' / p.lstrip('/')).read_text()))
    lua.execute("package.path=.....'/?.lua;'..package.path", str(ROOT / 'mod/lua/common').replace('\\', '/'))
    rig = lua.eval("require('hotw/fullBodyRig')")
    shift = lua.eval("require('hotw/shiftAnimation')")
    spec = rig.prepare((ROOT / 'mod/hotw/rigged/driver.dae').read_text())
    meta = json.loads((ROOT / 'mod/hotw/rigged/skeleton.json').read_text())
    names = [b['name'] for b in meta['bones']]
    index = {name: i for i, name in enumerate(names)}

    def matrices(pose):
        return [[pose[i][n] for n in range(1, 17)] for i in range(1, len(names) + 1)]

    identity = np.eye(4).ravel().tolist()
    phase = (meta['neutral'] - 1) / (meta['frames'] - 1)
    # A zero-weight paddle initializes reach's shared interpolation workspace.
    _, out = rig.pose(spec, phase, table(identity), None, None, 0, None, None, None, None,
                      table({'L': {}, 'R': {'clip': 'up', 'duration': 1, 'time': 0}}))
    wheel = matrices(out)
    bind = matrices(spec.bind)
    rest = matrices(spec.rest)
    grip = [shift.gripOffset(spec, 'R')[i] for i in range(1, 4)]
    contact = [0, -.025, 0]
    up = [0, 0, 1]
    shift.reach(spec, out, 'R', table(contact), 1, table(up), None, None, None)
    hint = matrices(out)
    h = index['DRIVER:RIG_HAND_R']
    f = index['DRIVER:RIG_ForeArm_R']
    hand = np.array(rest[h]).reshape(4, 4)
    local_forward = np.asarray(grip)
    local_forward /= np.linalg.norm(local_forward)
    across = np.linalg.inv(hand[:3, :3]) @ (
        np.array(rest[index['DRIVER:HAND_Index4']]).reshape(4, 4)[:3, 3] -
        np.array(rest[index['DRIVER:HAND_Pinkie4']]).reshape(4, 4)[:3, 3])
    across -= local_forward * np.dot(across, local_forward)
    across /= np.linalg.norm(across)
    local = np.column_stack((across, local_forward, np.cross(across, local_forward)))
    # Open palm, thumb inward. A modest tilt keeps the central contact reachable
    # without stretching the default arm (a perfectly parallel palm is too far).
    forward = np.array([0, -.55, np.sqrt(1 - .55 ** 2)])
    world = np.column_stack(([1, 0, 0], forward, np.cross([1, 0, 0], forward)))
    rotation = world @ local.T
    wrist = np.array(contact) - rotation @ grip
    upper = np.linalg.norm(np.array(rest[f]).reshape(4, 4)[:3, 3] -
                           np.array(rest[index['DRIVER:RIG_Arm_R']]).reshape(4, 4)[:3, 3])
    lower = np.linalg.norm(hand[:3, 3] - np.array(rest[f]).reshape(4, 4)[:3, 3])
    assert np.linalg.norm(wrist - np.array(wheel[index['DRIVER:RIG_Arm_R']]).reshape(4, 4)[:3, 3]) < upper + lower
    out = table(wheel)
    shift.reach(spec, out, 'R', table(contact), 1, table(up), None, None,
                table({'rotation': rotation.ravel().tolist(), 'wrist': wrist.tolist(),
                       'elbow': np.array(hint[f]).reshape(4, 4)[:3, 3].tolist(), 'blend': 1}))
    press = [np.array(a).reshape(4, 4) for a in matrices(out)]
    # Open fingers using the shipped anatomical rest locals, never closeGrip.
    finger_names = []
    for i, bone in enumerate(meta['bones']):
        if names[i].startswith('DRIVER:HAND_') and spec.sides[i + 1] == 'R':
            finger_names.append(names[i])
            parent = bone['parent'] - 1
            local_pose = np.linalg.inv(np.array(rest[parent]).reshape(4, 4)) @ np.array(rest[i]).reshape(4, 4)
            press[i] = press[parent] @ local_pose
    assert len(finger_names) == 15
    data = {'schema': 1, 'bones': meta['bones'], 'sides': [spec.sides[i + 1] for i in range(len(names))],
            'bind': bind, 'base': wheel, 'press': [a.ravel().tolist() for a in press],
            'gripOffset': grip, 'contact': contact, 'up': up, 'referenceWheel': identity,
            'frames': [1, 31], 'fps': 30, 'holdFrame': 16, 'holdPhase': .5,
            'sourceBlend': SOURCE.relative_to(ROOT).as_posix(), 'sourceBlendHash': sha(SOURCE),
            'originalBlendHashes': hashes, 'fingerBones': finger_names}
    (FOLDER / 'poses.json').write_text(json.dumps(data, separators=(',', ':')), encoding='utf-8')
    print('HOTW_HORN_PREPARED', json.dumps({'bones': len(names), 'originalBlends': len(hashes),
                                           'contact': contact, 'gripOffset': grip}))


if __name__ == '__main__':
    main()
