# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
root=Path(__file__).resolve().parents[2]
user=root/'Source/experiments/paddle-props/native-user'
(user/'current/mods').mkdir(parents=True,exist_ok=True)
with ZipFile(root/'Dist/hotw-editor-test.zip')as source,ZipFile(user/'current/mods/hotw-paddle-test.zip','w',ZIP_DEFLATED)as target:
    for entry in source.infolist():
        data=source.read(entry)
        if entry.filename.endswith('.lua'):
            data=(root/'Source/mod'/entry.filename).read_bytes()
        if entry.filename=='scripts/hotw/modScript.lua':
            data+=b"\nsetExtensionUnloadMode('hotwPaddlePropsTest','manual')\nextensions.load('hotwPaddlePropsTest')\n"
        target.writestr(entry.filename,data)
    target.writestr('lua/ge/extensions/hotwPaddlePropsTest.lua',(root/'Source/tests/game_paddle_props_validation.lua').read_bytes())
print(user)
