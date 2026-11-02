# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Locate the neutral grip inside the actual AC rim, including its axial depth.

Offline asset conversion only; the runtime needs neither KN5 nor Assetto Corsa.
"""
from pathlib import Path
import json
import xml.etree.ElementTree as E
import numpy as np
from ac_wheel_reference import wheel_reference
from read_kn5 import read

root = Path(__file__).resolve().parents[1]
center, basis, radius, reference = wheel_reference()
transform = np.eye(4)
transform[:3, :3] = np.array([[-1, 0, 0], [0, 0, 1], [0, 1, 0]]) @ basis.T * (.19 / radius)
transform[:3, 3] = -transform[:3, :3] @ center
conversion = np.eye(4)
conversion[:3, :3] = [[1, 0, 0], [0, 0, -1], [0, 1, 0]]
model = read(reference['file'])
world, below, meshes = {}, set(), []
for node in model['nodes']:
    local = np.array(node['matrix']).reshape(4, 4).T if node['kind'] == 1 else np.eye(4)
    world[node['name']] = world.get(node['parent'], np.eye(4)) @ local
    if node['name'] == 'STEER_HR' or node['parent'] in below:
        below.add(node['name'])
        if node['kind'] == 2:
            points = np.array([list(v[:3]) + [1] for v in node['vertices']])
            points = (points @ (transform @ conversion @ world[node['name']]).T)[:, :3]
            meshes.append((node['name'], points))
# The mesh reaching the outer edge contains the rim, excluding hub and trim.
mesh_name, points = max(meshes, key=lambda item: np.linalg.norm(item[1][:, [0, 2]], axis=1).max())
radial = np.linalg.norm(points[:, [0, 2]], axis=1)
angles = np.arctan2(points[:, 2], points[:, 0])
meta = json.loads((root / 'mod/hotw/rigged/skeleton.json').read_text())
doc = E.parse(root / 'mod/hotw/rigged/driver.dae')
ns = {'c': 'http://www.collada.org/2005/11/COLLADASchema'}
poses, names = [], {}
for bone in meta['bones']:
    arr = doc.find(f'.//c:float_array[@id="{bone["id"]}_anim_pose_array"]', ns)
    local = np.fromstring(arr.text, sep=' ').reshape(meta['frames'], 4, 4)[meta['neutral'] - 1]
    names[bone['name']] = len(poses)
    poses.append(poses[bone['parent'] - 1] @ local if bone['parent'] else local)
result = {'schema': 1, 'source': 'bmw_1m.kn5 / STEER_HR', 'rimMesh': mesh_name,
          'normalizedOuterRadius': .19, 'neutralFrame': meta['neutral'], 'contacts': {}}
for side, suffix in [('L', '1'), ('R', '4')]:
    knuckles = np.mean([poses[names['DRIVER:HAND_' + name + suffix]][:3, 3]
                        for name in ('Middle', 'Ring')], axis=0)
    angle = np.arctan2(knuckles[2], knuckles[0])
    difference = np.arctan2(np.sin(angles - angle), np.cos(angles - angle))
    section = points[(radial > .15) & (abs(difference) < np.radians(5))]
    assert len(section) >= 8, 'Insufficient rim cross-section samples'
    xy = np.c_[np.linalg.norm(section[:, [0, 2]], axis=1), section[:, 1]]
    fit = np.linalg.lstsq(np.c_[2 * xy, np.ones(len(xy))], (xy * xy).sum(axis=1), rcond=None)[0]
    section_radius = np.sqrt(fit[2] + (fit[:2] ** 2).sum())
    residual = float(np.max(abs(np.linalg.norm(xy - fit[:2], axis=1) - section_radius)))
    assert .16 < fit[0] < .185 and .05 < fit[1] < .09 and residual < .008
    contact = [float(fit[0] * np.cos(angle)), float(fit[1]), float(fit[0] * np.sin(angle))]
    result['contacts'][side] = {'position': contact, 'sectionRadius': float(section_radius),
                              'maxFitError': residual, 'sectionSamples': xy.tolist()}
    print(side, 'rim center in metres:', np.round(contact, 6), 'fit error:', round(residual, 6))
output = root / 'mod/hotw/rigged/grip.json'
output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
