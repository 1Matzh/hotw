# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Stage a disposable older-version addon to test a real release replacement."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import json
ROOT=Path(__file__).resolve().parents[2]
with ZipFile(ROOT/'Dist/hotw-1.0.0.zip')as source,ZipFile(ROOT/'Dist/hotw-updater-test.zip','w',ZIP_DEFLATED)as output:
    for entry in source.infolist():
        data=source.read(entry)
        if entry.filename=='scripts/hotw/modScript.lua':data+=b"\nextensions.load('hotwAddonUpdateTest')\nsetExtensionUnloadMode('hotwAddonUpdateTest','manual')\n"
        output.writestr(entry.filename,data)
    output.writestr('lua/ge/extensions/hotwAddonUpdateTest.lua',(ROOT/'Source/tests/game_addon_updater_validation.lua').read_bytes())
with ZipFile(ROOT/'Dist/hotw-hub-addon-1.0.0.zip')as source,ZipFile(ROOT/'Dist/hotw-updater-addon-test.zip','w',ZIP_DEFLATED)as output:
    for entry in source.infolist():
        data=source.read(entry)
        if entry.filename in('hotw/hub/addon.json','hotw/hub/addon-version.json','mod_info/hotw-hub/info.json'):
            info=json.loads(data);info['version']='0.9.0';data=json.dumps(info).encode()
        output.writestr(entry.filename,data)
print('Real updater validation ZIPs prepared; production version remains 1.0.0')
