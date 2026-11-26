# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Add the local Hub test extension to a disposable copy of the production ZIP."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
root=Path(__file__).resolve().parents[2]
with ZipFile(root/'Dist/hotw-1.0.0.zip') as source, ZipFile(root/'Dist/hotw-hub-test.zip','w',ZIP_DEFLATED) as target:
    for entry in source.infolist():
        data=source.read(entry)
        if entry.filename=='scripts/hotw/modScript.lua':
            data+=b"\nsetExtensionUnloadMode('hotwHubTest','manual')\nextensions.load('hotwHubTest')\n"
        target.writestr(entry.filename,data)
    target.write(root/'Source/tests/game_hub_validation.lua','lua/ge/extensions/hotwHubTest.lua')
print('Native local Hub test package ready.')
