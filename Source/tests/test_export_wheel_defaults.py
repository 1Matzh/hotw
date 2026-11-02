# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Validate release profiles and the author's explicit import workflow."""
import importlib.util
import json
from pathlib import Path
import tempfile

root = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('export_wheel_defaults', root / 'tools/export_wheel_defaults.py')
exporter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(exporter)
bundled = json.loads((root / 'mod/hotw/handsDefaults.json').read_text())
bundled=bundled.get('wheels',bundled)
assert bundled, 'The release must contain wheel configurations'
with tempfile.TemporaryDirectory() as directory:
    settings, output = Path(directory) / 'wheels.json', Path(directory) / 'defaults.json'
    settings.write_text(json.dumps({'schema': 3, 'wheels': bundled}))
    assert exporter.export(settings, output) == len(bundled)
    assert json.loads(output.read_text())['wheels'] == bundled, 'Every packaged configuration passes the runtime validator'
    original = settings.read_bytes()
    profile = next(iter(bundled.values()))
    profile['arms']={'elbowWidth':.12}
    settings.write_text(json.dumps({'schema': 1, 'wheels': {'vehicle::new_wheel': profile}}))
    exporter.export(settings, output)
    merged = json.loads(output.read_text())['wheels']
    assert set(merged) == set(bundled) | {'new_wheel'}
    assert merged['new_wheel'] == {side:profile[side] for side in ('L','R')} and 'vehicle::new_wheel' not in merged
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
    grip={'position':[.01,.02,.03],'rotation':[0,0,0],'gripRotation':[12,-90,24]}
    settings.write_text(json.dumps({'schema':1,'wheels':{},'shifters':{'column':{'R':grip}}}))
    exporter.export(settings,output)
    settings.write_text(json.dumps({'schema':1,'wheels':{},'shifters':{'column':{'L':grip}}}))
    exporter.export(settings,output)
    assert json.loads(output.read_text())['shifters']['column']=={'R':grip,'L':grip},'Import overwrote the other anatomical hand'
    before=output.read_bytes()
    settings.write_text(json.dumps({'schema':1,'wheels':{},'shifters':{'broken':{'R':{'position':[8,0,0],'rotation':[0,0,0]}}}}))
    try:exporter.export(settings,output)
    except ValueError:pass
    else:raise AssertionError('Invalid shifter calibration accepted')
    assert output.read_bytes()==before
print(f'PASS: {len(bundled)} bundled profiles, runtime validation, merge, legacy import and failed-import preservation.')
