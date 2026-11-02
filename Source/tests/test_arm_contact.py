# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Check anatomical length/shoulder constraints and reachable/unreachable targets."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from arm_contact_ik import solve

s=np.array([0.,0.,0.])
e=np.array([.3,0.,0.])
w=np.array([.3,.25,0.])
for angle in np.linspace(-.8,.8,101):
    target=np.array([.28,.22+angle*.07,angle*.05])
    elbow,wrist=solve(s,e,w,target)
    assert np.linalg.norm(wrist-target)<1e-8
    assert abs(np.linalg.norm(elbow-s)-.3)<1e-8
    assert abs(np.linalg.norm(wrist-elbow)-.25)<1e-8
    assert np.isfinite(elbow).all()
for target in ([5,0,0],[0,0,0],[.1,0,0]):
    elbow,wrist=solve(s,e,w,target)
    assert np.isfinite(elbow).all() and np.isfinite(wrist).all()
    assert abs(np.linalg.norm(elbow-s)-.3)<1e-8
    assert abs(np.linalg.norm(wrist-elbow)-.25)<1e-8
for sign in (-1, 1):
    previous = None
    for angle in np.linspace(-.8,.8,101):
        target=np.array([angle*.03,.35,0.])
        elbow,wrist=solve(s,e,w,target,[sign,-.1,-1])
        assert elbow[0]*sign > 0 and elbow[2] < 0
        assert np.linalg.norm(wrist-target)<1e-8
        assert abs(np.linalg.norm(elbow-s)-.3)<1e-8
        assert abs(np.linalg.norm(wrist-elbow)-.25)<1e-8
        if previous is not None:
            assert np.linalg.norm(elbow-previous)<.01, 'Elbow flipped'
        previous=elbow
print('PASS: bilateral elbow poles, continuity, contact, preserved lengths and reach limits.')
