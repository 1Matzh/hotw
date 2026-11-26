# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Add only the native integration harness to an otherwise verified release ZIP."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
root=Path(__file__).resolve().parents[2]
with ZipFile(root/'Dist/hotw-1.0.0.zip')as source,ZipFile(root/'Dist/hotw-original-driver-test.zip','w',ZIP_DEFLATED)as target:
 for name in source.namelist():
  data=source.read(name)
  if name=='scripts/hotw/modScript.lua':data+=b"\nextensions.load('hotwOriginalValidation')\nsetExtensionUnloadMode('hotwOriginalValidation','manual')\n"
  target.writestr(name,data)
 target.writestr('lua/ge/extensions/hotwOriginalValidation.lua',(root/'Source/tests/game_original_driver_validation.lua').read_bytes())
print('Original driver native integration package ready.')
