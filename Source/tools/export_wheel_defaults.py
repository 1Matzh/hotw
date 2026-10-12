"""Import author calibrations into the bundled defaults before building a release."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/vendor'))
from lupa.luajit21 import LuaRuntime


def export(settings_path, output_path):
    source = json.loads(settings_path.read_text(encoding='utf-8-sig'))
    if source.get('schema') not in (1, 2, 3) or not isinstance(source.get('wheels'), dict):
        raise ValueError('Expected a settings/hotw/wheels.json file with schema 1, 2 or 3.')
    defaults = json.loads(output_path.read_text(encoding='utf-8-sig')) if output_path.exists() else {}
    lua = LuaRuntime(unpack_returned_tuples=True)
    validator = lua.execute((ROOT / 'mod/lua/common/hotw/wheelSettings.lua').read_text(encoding='utf-8')).validate

    def to_lua(value):
        if isinstance(value, dict):
            return lua.table_from({key: to_lua(item) for key, item in value.items()})
        if isinstance(value, list):
            return lua.table_from([to_lua(item) for item in value])
        return value

    # Match the runtime's legacy-key migration: explicit mesh keys take priority.
    imported = dict(source['wheels'])
    for key in sorted(source['wheels']):
        mesh = key.rsplit('::', 1)[-1]
        if mesh != key:
            imported.setdefault(mesh, source['wheels'][key])
    defaults.update({key: value for key, value in imported.items() if '::' not in key})
    clean = {}
    for key, value in defaults.items():
        try:
            result = validator(to_lua(value))
        except Exception as error:
            raise ValueError(f'Invalid configuration for {key}: {error}') from error
        clean[key] = {
            side: {field: [result[side][field][axis] for axis in range(1, 4)]
                   for field in ('position', 'rotation')}
            for side in ('L', 'R', 'arms')
        }
        clean[key]['arms'].update(natural=result.arms.natural, bend=result.arms.bend, elbowWidth=result.arms.elbowWidth)
    output_path.write_text(json.dumps(clean, indent=2, sort_keys=True, allow_nan=False) + '\n', encoding='utf-8')
    return len(clean)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--settings', required=True, type=Path, help='Author settings/hotw/wheels.json to import.')
    args = parser.parse_args()
    output = ROOT / 'mod/hotw/wheelDefaults.json'
    count = export(args.settings, output)
    print(f'Exported {count} bundled wheel configurations to {output}')
