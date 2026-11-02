# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Import AC's local joint motion, without meshes or vehicle-specific placement."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from read_kn5 import Reader

ROOT = Path(__file__).resolve().parents[1]


def read_clip(path):
    reader = Reader(path)
    version, count = reader.unpack('2I')
    if version != 1:
        raise ValueError(f'Expected KSANIM v1: {path}')
    result = {}
    for _ in range(count):
        name, frames = reader.text(), reader.integer()
        result[name] = np.array([reader.unpack('16f') for _ in range(frames)]).reshape(-1, 4, 4).transpose(0, 2, 1)
    assert reader.offset == len(reader.data)
    return result


def export(root, output):
    sources = {'lever': ('bmw_1m', 'shift'), 'up': ('ferrari_458', 'shift_up'), 'down': ('ferrari_458', 'shift_dw')}
    result = {'schema': 1, 'clips': {}}
    provenance = {}
    for key, (car, name) in sources.items():
        path = root / 'content/cars' / car / 'animations' / (name + '.ksanim')
        source = read_clip(path)
        frames = len(next(iter(source.values())))
        assert all(len(a) == frames for a in source.values())
        joints = {}
        for bone, poses in source.items():
            # Rotational delta in the joint's own axes; never copy source-car placement.
            delta = np.linalg.inv(poses[0]) @ poses
            delta[:, :3, 3] = 0
            if np.max(np.abs(delta - np.eye(4))) < 1e-5:
                continue
            assert np.allclose(np.linalg.det(delta[:, :3, :3]), 1, atol=1e-4)
            joints[bone] = [float(f'{v:.8g}') for v in delta.reshape(-1)]
        result['clips'][key] = {'frames': frames, 'joints': joints}
        provenance[key] = {'source': path.relative_to(root).as_posix(), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'frames': frames, 'animatedJoints': list(joints)}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, separators=(',', ':')) + '\n', encoding='utf-8')
    (ROOT / 'assets/ac_sdk/shift-provenance.json').write_text(json.dumps(provenance, indent=2) + '\n', encoding='utf-8')
    print({key: len(value['joints']) for key, value in result['clips'].items()})


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--ac-root', type=Path, default=Path('G:/SteamLibrary/steamapps/common/assettocorsa'))
    parser.add_argument('--output', type=Path, default=ROOT / 'mod/hotw/rigged/shifts.json')
    args = parser.parse_args()
    export(args.ac_root, args.output)
