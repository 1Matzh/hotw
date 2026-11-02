# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Blend the existing calf and ankle bones; preserve the authored neutral skin.

This is an asset preparation step. Existing toe influences on the boot are
merged into the ankle, allowing that existing toe node to provide a calf
extension endpoint. The long calf uses linear axial stretch, with shoe twist
restricted to its final cuff band. No vertices or weights change in the game.
"""
import numpy as np


def calf_skin(positions, normals, influences, names, inverse_binds, neutral):
    frames = [neutral[name] @ bind for name, bind in zip(names, inverse_binds)]
    legs = {}
    for side in ('L', 'R'):
        shin, ankle, endpoint = 'DRIVER:RIG_Shin_'+side, 'DRIVER:RIG_Hill_'+side, 'DRIVER:RIG_Foot_'+side
        if shin in names and ankle in names and endpoint in names:
            k, a = neutral[shin][:3, 3], neutral[ankle][:3, 3]
            legs[names.index(shin)] = (names.index(ankle), names.index(endpoint), k, a-k)
    changed = 0
    for index, original in enumerate(influences):
        old = sum(weight * frames[joint] for joint, weight in original)
        posed = (old @ np.r_[positions[index], 1.])[:3]
        weights = dict(original)
        touched = False
        for shin, (ankle, endpoint, knee, direction) in legs.items():
            # The boot was already rigid relative to its ankle in the runtime.
            # Baking this merge preserves that boot pose exactly and frees its
            # existing toe bone for the extension endpoint (still 55 bones).
            toe_weight=weights.pop(endpoint,0.)
            if toe_weight:
                weights[ankle]=weights.get(ankle,0.)+toe_weight
                touched=True
            weight = dict(original).get(shin, 0.)
            if not weight:
                continue
            t = np.clip((posed-knee) @ direction / (direction @ direction), 0., 1.)
            if t < 1e-7:
                continue
            touched = True
            # Matching proximal/distal rotation deltas with linear weights
            # gives an affine axial stretch, rather than a bowed LBS segment.
            cuff=float(np.clip((t-.94)/.04,0.,1.));cuff=cuff*cuff*(3-2*cuff)
            old_ankle=weights.get(ankle,0.)
            weights[shin] -= weight*(t+(1-t)*cuff)
            weights[endpoint] = weights.get(endpoint,0.)+(weight*t+old_ankle)*(1-cuff)
            weights[ankle] = (weight+old_ankle)*cuff
        if not touched:
            continue
        current = sorted(((joint, weight) for joint, weight in weights.items() if weight > 1e-7),
                         key=lambda item: (-item[1], item[0]))[:4]
        total = sum(weight for _, weight in current)
        current = [(joint, weight/total) for joint, weight in current]
        if dict(current) == dict(original):
            continue
        new = sum(weight * frames[joint] for joint, weight in current)
        # Preserve both neutral vertices and normals despite differing
        # authored calf/ankle axes. Only the deformation under movement changes.
        positions[index] = np.linalg.solve(new, old @ np.r_[positions[index], 1.])[:3]
        normal = np.linalg.solve(new[:3, :3], old[:3, :3] @ normals[index])
        normals[index] = normal/max(1e-12, np.linalg.norm(normal))
        influences[index] = current
        changed += 1
    return changed
