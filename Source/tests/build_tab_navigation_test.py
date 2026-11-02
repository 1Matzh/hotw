# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
root=Path(__file__).resolve().parents[2]
with ZipFile(root/'Dist/hotw-0.4.1.zip')as source,ZipFile(root/'Dist/hotw-tab-navigation-test.zip','w',ZIP_DEFLATED)as target:
    for entry in source.infolist():
        data=source.read(entry)
        if entry.filename=='scripts/hotw/modScript.lua':
            data+=b"\nsetExtensionUnloadMode('hotwTabTest','manual')\nextensions.load('hotwTabTest')\n"
        target.writestr(entry.filename,data)
    target.writestr('lua/ge/extensions/hotwTabTest.lua',(root/'Source/tests/game_tab_navigation.lua').read_bytes())
    target.writestr('ui/ui-vue/mods/hotw/index.js',(root/'Source/tests/game_tab_navigation_ui.js').read_bytes())
print('Built native tab-navigation regression ZIP.')
