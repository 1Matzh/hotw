# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
from pathlib import Path
import argparse,json
from zipfile import ZipFile, ZIP_DEFLATED
root=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=root/'Dist/hotw-editor-test.zip');p.add_argument('--quick',action='store_true');args=p.parse_args()
user=root/'Source/experiments/paddle-props/native-user'
(user/'current/mods').mkdir(parents=True,exist_ok=True)
with ZipFile(args.source)as source,ZipFile(user/'current/mods/hotw-paddle-test.zip','w',ZIP_DEFLATED)as target:
    for entry in source.infolist():
        data=source.read(entry)
        if entry.filename.endswith('.lua'):
            data=(root/'Source/mod'/entry.filename).read_bytes()
        if entry.filename=='scripts/hotw/modScript.lua':
            data+=b"\nsetExtensionUnloadMode('hotwPaddlePropsTest','manual')\nextensions.load('hotwPaddlePropsTest')\n"
        target.writestr(entry.filename,data)
    target.writestr('lua/ge/extensions/hotwPaddlePropsTest.lua',(root/'Source/tests/game_paddle_props_validation.lua').read_bytes())
    target.writestr('hotw/testing/paddle-validation.json',json.dumps({'quick':args.quick}))
print(user)
