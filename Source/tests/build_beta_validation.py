# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Instrumented package for release UI validation; never part of the release."""
from pathlib import Path
import zipfile

root = Path(__file__).resolve().parents[2]
with zipfile.ZipFile(root / 'Dist/handsonthewheel-beta-test.zip', 'w', zipfile.ZIP_DEFLATED) as archive:
    for path in (root / 'Source/mod').rglob('*'):
        if not path.is_file():
            continue
        name = path.relative_to(root / 'Source/mod').as_posix()
        data = path.read_bytes()
        if name == 'lua/ge/extensions/hotw.lua':
            instrumentation = """
local test=require('hotw/gameCalibrationTest')
local update=M.onUpdate
M.onUpdate=function(dt) update(dt); test.update(dt) end
M.calibrationTestUI=test.ui
local ik=require('hotw/clipIK')
local originalBuild=ik.buildEditor
local builds=0
ik.buildEditor=function(...) builds=builds+1; return originalBuild(...) end
M.betaBuildCount=function() return builds end
return M
"""
            data = data.decode().replace('return M', instrumentation).encode()
        archive.writestr(name, data)
    archive.writestr('lua/common/hotw/gameCalibrationTest.lua', (root / 'Source/tests/game_calibration.lua').read_bytes())
    archive.writestr('ui/ui-vue/mods/hotw/index.js', (root / 'Source/tests/game_beta_ui.js').read_bytes())
print('Built beta UI validation package.')
