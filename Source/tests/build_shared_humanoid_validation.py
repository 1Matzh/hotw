# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
from pathlib import Path
import argparse
from zipfile import ZipFile,ZIP_DEFLATED
ROOT=Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser();parser.add_argument('--archive',default='hotw-100.zip');args=parser.parse_args()
with ZipFile(ROOT/'Dist'/args.archive)as source,ZipFile(ROOT/'Dist/hotw-shared-rig-test.zip','w',ZIP_DEFLATED)as target:
 for name in source.namelist():
  data=source.read(name)
  if name=='scripts/hotw/modScript.lua':data+=b"\nextensions.load('hotwSharedValidation')\nsetExtensionUnloadMode('hotwSharedValidation','manual')\n"
  target.writestr(name,data)
 target.writestr('lua/ge/extensions/hotwSharedValidation.lua',(ROOT/'Source/tests/game_shared_humanoid_validation.lua').read_bytes())
print('Shared humanoid integration test package ready.')
