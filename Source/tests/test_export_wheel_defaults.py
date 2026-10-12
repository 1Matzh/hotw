"""Validate release profiles and the author's explicit import workflow."""
import importlib.util
import json
from pathlib import Path
import tempfile

root = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('export_wheel_defaults', root / 'tools/export_wheel_defaults.py')
exporter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(exporter)
bundled = json.loads((root / 'mod/hotw/wheelDefaults.json').read_text())
for profile in bundled.values():profile['arms'].setdefault('elbowWidth',0)
assert bundled, 'The release must contain wheel configurations'
with tempfile.TemporaryDirectory() as directory:
    settings, output = Path(directory) / 'wheels.json', Path(directory) / 'defaults.json'
    settings.write_text(json.dumps({'schema': 3, 'wheels': bundled}))
    assert exporter.export(settings, output) == len(bundled)
    assert json.loads(output.read_text()) == bundled, 'Every packaged configuration passes the runtime validator'
    original = settings.read_bytes()
    profile = next(iter(bundled.values()))
    profile['arms']['elbowWidth']=.12
    settings.write_text(json.dumps({'schema': 1, 'wheels': {'vehicle::new_wheel': profile}}))
    exporter.export(settings, output)
    merged = json.loads(output.read_text())
    assert set(merged) == set(bundled) | {'new_wheel'}
    assert merged['new_wheel'] == profile and 'vehicle::new_wheel' not in merged
    before = output.read_bytes()
    invalid = json.loads(json.dumps(profile)); invalid['L']['position'][0] = 9
    settings.write_text(json.dumps({'schema': 3, 'wheels': {'bad_wheel': invalid}}))
    try:
        exporter.export(settings, output)
    except ValueError:
        pass
    else:
        raise AssertionError('Out-of-range author profiles must be rejected')
    assert output.read_bytes() == before, 'A failed import preserves the last valid defaults'
    settings.write_bytes(original)
    exporter.export(settings, output)
    assert settings.read_bytes() == original, 'Import never changes the player file'
print(f'PASS: {len(bundled)} bundled profiles, runtime validation, merge, legacy import and failed-import preservation.')
