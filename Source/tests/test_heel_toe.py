# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Rigid heel-and-toe contact across characters, shoe sizes and moving pedals."""
from pathlib import Path
import json, sys
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua = LuaRuntime(unpack_returned_tuples=True)

def table(x):
    if isinstance(x, dict): return lua.table_from({k: table(v) for k, v in x.items()})
    if isinstance(x, list): return lua.table_from([table(v) for v in x])
    return x

lua.execute("package.path=.....'/?.lua;'..package.path", str(root / 'mod/lua/common').replace('\\', '/'))
lua.globals().jsonReadFile = lambda p: table(json.loads((root / 'mod' / p.lstrip('/')).read_text()))
lua.globals().readFile = lambda p: (root / 'mod' / p.lstrip('/')).read_text()
rig = lua.eval("require('hotw/fullBodyRig')")
def matrix(v): return np.array([v[i] for i in range(1, 17)]).reshape(4, 4)
def vector(v): return np.array([v[i] for i in range(1, 4)])
def point(frame, v): return frame[:3, :3] @ vector(v) + frame[:3, 3]
source = (root / 'mod/hotw/rigged/driver.dae').read_text()
characters = json.loads((root / 'mod/hotw/characters.json').read_text())['characters']
identity = table(np.eye(4).ravel().tolist())
cases = 0
for character in characters:
    for size in (.5, 1, 1.5):
        spec = rig.prepare(source, character['feet'], table({'body': 1, 'hands': 1, 'feet': size}))
        contact = spec.feet.R
        length = np.linalg.norm(vector(contact.heel) - vector(contact.position))
        for spacing in (.35, .6, .85):
            brake = np.array([-.1, -.5, -.25])
            gas = brake + np.array([-length * spacing, -.02, -.025])
            previous = None
            for weight in np.linspace(0, 1, 31):
                pad = table({'position': brake.tolist(), 'normal': [0, 1, 0], 'forward': [0, 0, 1],
                             'heelToe': {'position': gas.tolist(), 'forward': [0, 0, 1], 'weight': float(weight)}})
                frame = matrix(rig.footFrame(spec, 'R', pad))
                np.testing.assert_allclose(point(frame, contact.position), brake, atol=1e-7)
                np.testing.assert_allclose(frame[:3, :3].T @ frame[:3, :3], np.eye(3), atol=1e-7)
                np.testing.assert_allclose(np.linalg.det(frame[:3, :3]), 1, atol=1e-7)
                heel = point(frame, contact.heel)
                np.testing.assert_allclose(np.linalg.norm(heel-brake), length, atol=1e-7)
                if previous is not None: assert np.linalg.norm(heel-previous) < length * .08
                previous = heel
                if weight == 1 and pad.heelToeWeight == 1:
                    np.testing.assert_allclose(heel[:2], gas[:2], atol=1e-7)
                    assert heel[2] < gas[2], 'Heel should touch the lower portion of the accelerator'
                    # Native pose path must retain the exact toe contact.
                    _, pose = rig.pose(spec, .5, identity, None, None, 0, 0, table({'R': pad}))
                    np.testing.assert_allclose(matrix(pose[spec.legs.R.ankle]), frame, atol=1e-7)
                cases += 1
        # Unreachable pedals must not stretch or flip the shoe; clutch ignores heel data.
        plain = {'position': [-.1, -.5, -.25], 'normal': [0, 1, 0], 'forward': [0, 0, 1]}
        wide = {**plain, 'heelToe': {'position': [-1, -.5, -.25], 'forward': [0, 0, 1], 'weight': 1}}
        np.testing.assert_allclose(matrix(rig.footFrame(spec, 'R', table(wide))),
                                   matrix(rig.footFrame(spec, 'R', table(plain))), atol=1e-7)
        np.testing.assert_allclose(matrix(rig.footFrame(spec, 'L', table(wide))),
                                   matrix(rig.footFrame(spec, 'L', table(plain))), atol=1e-7)

# The solver is independent of cabin orientation and follows live pedal motion.
spec = rig.prepare(source)
contact = spec.feet.R
length = np.linalg.norm(vector(contact.heel)-vector(contact.position))
# Reproduce the reported almost-upright combined stance: the shoe's saved
# accelerator direction points outward, but the actual pedal runs upward.
brake = np.array([-.1, -.5, -.25])
gas = brake + np.array([-.6*length, 0, -.05*length])
plain = {'position': brake.tolist(), 'normal': [0,1,0], 'forward': [0,0,1]}
bad = {**plain, 'heelToe': {'position': gas.tolist(), 'forward': [-.6,0,.8], 'weight': 1}}
fixed = {**plain, 'heelToe': {'position': gas.tolist(), 'forward': [0,0,1], 'weight': 1}}
old_heel = point(matrix(rig.footFrame(spec, 'R', table(bad))), contact.heel)-brake
new_heel = point(matrix(rig.footFrame(spec, 'R', table(fixed))), contact.heel)-brake
old_angle = np.rad2deg(np.arctan2(-old_heel[0], -old_heel[2]))
new_angle = np.rad2deg(np.arctan2(-new_heel[0], -new_heel[2]))
assert 35 < new_angle < 40 and new_angle-old_angle > 35, 'Combined foot must swing visibly toward the accelerator'
np.testing.assert_allclose(new_heel[0], gas[0]-brake[0], atol=1e-7)
print(f'PASS: diagonal accelerator calibration regression: heel swing {old_angle:.1f} -> {new_angle:.1f} degrees with exact brake toe contact.')
angle = .7
rotation = np.array([[np.cos(angle), -np.sin(angle), 0], [np.sin(angle), np.cos(angle), 0], [0, 0, 1]])
offset = np.array([.3, -.2, .1])
previous = None
for travel in np.linspace(0, .06, 61):
    brake = np.array([-.02, -.5-travel, -.25])
    gas = np.array([-.14, -.51-travel*.5, -.275])
    pad = {'position': brake.tolist(), 'normal': [0, 1, 0], 'forward': [0, 0, 1],
           'heelToe': {'position': gas.tolist(), 'forward': [0, 0, 1], 'weight': 1}}
    frame = matrix(rig.footFrame(spec, 'R', table(pad)))
    changed = {'position': (rotation@brake+offset).tolist(), 'normal': (rotation@np.array([0,1,0])).tolist(),
               'forward': [0, 0, 1], 'heelToe': {'position': (rotation@gas+offset).tolist(), 'forward': [0,0,1], 'weight': 1}}
    rotated = matrix(rig.footFrame(spec, 'R', table(changed)))
    np.testing.assert_allclose(rotated[:3, :3], rotation@frame[:3, :3], atol=1e-7)
    np.testing.assert_allclose(rotated[:3, 3], rotation@frame[:3, 3]+offset, atol=1e-7)
    if previous is not None: assert np.linalg.norm(frame[:3, 3]-previous) < .004
    previous = frame[:3, 3]
    np.testing.assert_allclose(point(frame, contact.position), brake, atol=1e-7)
print(f'PASS: {cases} rigid contact poses across {len(characters)} characters / three sizes; live pedal travel, cabin rotation, clutch and unreachable targets.')
