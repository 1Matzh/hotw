# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import argparse,json
root=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--label',default='before');p.add_argument('--source',type=Path,default=Path('G:/SteamLibrary/steamapps/userfolder/BeamNG.drive/current/mods/gameplay/hotw-0.4.1.zip'));a=p.parse_args()
with ZipFile(a.source)as source,ZipFile(root/'Dist/hotw-stutter-test.zip','w',ZIP_DEFLATED)as out:
    for info in source.infolist():
        data=source.read(info)
        if info.filename=='scripts/hotw/modScript.lua':data+=b"\nsetExtensionUnloadMode('hotwStutterTest','manual')\nextensions.load('hotwStutterTest')\n"
        out.writestr(info.filename,data)
    out.writestr('lua/ge/extensions/hotwStutterTest.lua',(root/'Source/tests/game_stutter_validation.lua').read_bytes())
    out.writestr('hotw/testing/stutter-request.json',json.dumps({'label':a.label}))
print('Built native stutter and mod-vehicle regression:',a.label)
