# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Include approved pedal calibrations without changing the shared base pose."""
import argparse
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/vendor'))
from lupa.luajit21 import LuaRuntime


def export(settings_path, output_path):
    source = json.loads(settings_path.read_text(encoding='utf-8-sig'))
    if not isinstance(source.get('poses'), dict):
        raise ValueError('Expected settings/hotw/feet.json (or legacy pedals.json) with a poses object.')
    defaults = json.loads(output_path.read_text(encoding='utf-8-sig'))
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute("package.path=.....'/?.lua;'..package.path", str(ROOT / 'mod/lua/common').replace('\\', '/'))
    validator = lua.execute((ROOT / 'mod/lua/common/hotw/pedalSettings.lua').read_text(encoding='utf-8')).validate

    def table(value):
        if isinstance(value, dict):
            return lua.table_from({k: table(v) for k, v in value.items()})
        if isinstance(value, list):
            return lua.table_from([table(v) for v in value])
        return value

    def vector(value):
        if not isinstance(value, list) or len(value) != 3 or not all(
            isinstance(n, (int, float)) and not isinstance(n, bool) and math.isfinite(n) for n in value
        ):
            raise ValueError('Invalid pedal contact vector.')
        return value

    imported = dict(defaults.get('calibrations', {}))
    for key,value in sorted(source['poses'].items()):
        shared='::'.join(key.split('::')[-2:])
        if shared not in source['poses'] or shared==key:
            imported[shared]=value
    clean = {}
    for key, value in sorted(imported.items()):
        try:
            mesh, signal = key.split('::')
            if not mesh or signal not in ('throttle', 'brake', 'clutch'):
                raise ValueError('Invalid pedal key.')
            pose = validator(table(value))
            contact = {field: vector(value['contact'][field]) for field in ('position', 'normal', 'forward')}
            normal, forward = contact['normal'], contact['forward']
            cross = [normal[1]*forward[2]-normal[2]*forward[1], normal[2]*forward[0]-normal[0]*forward[2], normal[0]*forward[1]-normal[1]*forward[0]]
            if sum(n*n for n in cross) < 1e-10:
                raise ValueError('Degenerate pedal contact axes.')
            for field in ('width', 'length', 'area'):
                if field in value['contact']:
                    n = value['contact'][field]
                    if not isinstance(n, (int, float)) or isinstance(n, bool) or not math.isfinite(n) or n <= 0:
                        raise ValueError('Invalid pedal contact size.')
                    contact[field] = n
            clean[key] = {field: [pose[field][i] for i in range(1, 4)] for field in ('position', 'rotation')}
            clean[key]['contact'] = contact
        except Exception as error:
            raise ValueError(f'Invalid calibration for {key}: {error}') from error
    defaults['calibrations'] = clean
    output_path.write_text(json.dumps(defaults, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    return len(clean)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--settings', required=True, type=Path)
    args = parser.parse_args()
    output = ROOT / 'mod/hotw/feetDefaults.json'
    print(f'Exported {export(args.settings, output)} bundled pedal calibrations to {output}')
