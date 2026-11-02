# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
from pathlib import Path
import zipfile
root=Path(__file__).resolve().parents[2]
with zipfile.ZipFile(root/'Dist/handsonthewheel-full-body-test.zip','w',zipfile.ZIP_DEFLATED) as z:
    for name in (root/'Source/package-files.txt').read_text().splitlines():
        if not name or name.startswith('#'): continue
        path=root/'Source/mod'/name
        data=path.read_bytes()
        if name=='scripts/hotw/modScript.lua':
            data+=b"\nextensions.load('hotwFullBodyTest')\nsetExtensionUnloadMode('hotwFullBodyTest','manual')\n"
        z.writestr(name,data)
    z.writestr('lua/ge/extensions/hotwFullBodyTest.lua',(root/'Source/tests/game_full_body_validation.lua').read_bytes())
    z.writestr('ui/ui-vue/mods/hotw/index.js',(root/'Source/tests/game_feet_ui.js').read_bytes())
print('Built full-body integration validation package, separate from beta 0.1.0.')
