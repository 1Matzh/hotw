# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
from pathlib import Path
import zipfile

root = Path(__file__).resolve().parents[2]
with zipfile.ZipFile(root/'Dist/handsonthewheel-bug-test.zip', 'w', zipfile.ZIP_DEFLATED) as archive:
    for path in (root/'Source/mod').rglob('*'):
        if not path.is_file():
            continue
        name = path.relative_to(root/'Source/mod').as_posix()
        data = path.read_bytes()
        if name == 'lua/ge/extensions/hotw.lua':
            data = data.decode().replace('return M', "local test=require('hotw/gameBugValidation'); local update=M.onUpdate; M.onUpdate=function(dt) update(dt); test.update(dt) end; return M").encode()
        archive.writestr(name, data)
    archive.writestr('lua/common/hotw/gameBugValidation.lua', (root/'Source/tests/game_bug_validation.lua').read_bytes())
print('Built temporary bug-validation package.')
