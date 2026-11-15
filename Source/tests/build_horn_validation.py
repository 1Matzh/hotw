# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import json
root=Path(__file__).resolve().parents[2]
version=json.loads((root/'Source/mod/mod_info/handsonthewheel/info.json').read_text())['version']
with ZipFile(root/f'Dist/hotw-{version}.zip')as source,ZipFile(root/'Dist/hotw-horn-test.zip','w',ZIP_DEFLATED)as target:
 for entry in source.infolist():
  data=source.read(entry)
  if entry.filename=='scripts/hotw/modScript.lua':data+=b"\nsetExtensionUnloadMode('hotwHornTest','manual')\nextensions.load('hotwHornTest')\n"
  if entry.filename=='hotw/handsDefaults.json':
   defaults=json.loads(data);defaults['wheels'].pop('etk800_steer',None);data=json.dumps(defaults).encode('utf-8')
  target.writestr(entry.filename,data)
 target.write(root/'Source/tests/game_horn_validation.lua','lua/ge/extensions/hotwHornTest.lua')
 target.write(root/'Source/tests/game_auto_hands_validation.lua','lua/common/hotw/autoHandsTest.lua')
print('Native horn and automatic-hand test package ready.')
